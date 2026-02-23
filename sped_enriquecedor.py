"""
SPED PIS/COFINS — Extrator & Enriquecedor Gráfico
Requisito: Python 3.8+  (tkinter já incluso)
Uso: python sped_enriquecedor.py
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import re, os, unicodedata, threading, datetime

# ── Cores ─────────────────────────────────────────────────────────────────────
BG      = "#0d1117"
BG2     = "#161b27"
BG3     = "#1c2133"
BG4     = "#212840"
ACCENT  = "#4f8ef7"
ACCENT2 = "#3dd6f5"
SUCCESS = "#2ecc88"
WARN    = "#f5a623"
DANGER  = "#f05252"
TEXT    = "#dde3f0"
TEXT2   = "#7a85a0"
BORDER  = "#252d45"
SEL     = "#2a4080"

FN  = ("Segoe UI", 10)
FNB = ("Segoe UI", 10, "bold")
FNH = ("Segoe UI", 13, "bold")
FNS = ("Segoe UI",  8)
FMO = ("Consolas",  9)

# ── Descrições ────────────────────────────────────────────────────────────────
DESC_REG = {
    '0000':'Abertura do Arquivo',              '0001':'Abertura do Bloco 0',
    '0100':'Dados do Contador',                '0110':'Regime Tributário',
    '0140':'Identificação do Estabelecimento', '0150':'Cadastro de Participantes',
    '0190':'Unidades de Medida',               '0200':'Identificação do Item',
    '0205':'Alterações do Item',               '0206':'Plano de Contas',
    '0400':'Natureza da BC Créditos',          '0450':'Informação Complementar',
    '0500':'Plano de Contas Contábil',         '0990':'Encerramento Bloco 0',
    'A001':'Abertura Bloco A','A010':'Identificação','A100':'Documento NFS-e',
    'A170':'Itens do Documento','A990':'Encerramento Bloco A',
    'C001':'Abertura Bloco C','C010':'Identificação','C100':'Documento NF-e/NF',
    'C110':'Inf. Complementar','C120':'Complemento Importação',
    'C170':'Itens do Documento','C990':'Encerramento Bloco C',
    'D001':'Abertura Bloco D','D010':'Identificação','D100':'Doc. de Transporte',
    'D101':'Totais CT-e','D200':'Operação Ativa CT-e','D990':'Encerramento Bloco D',
    'F001':'Abertura Bloco F','F010':'Identificação',
    'F100':'Demais Documentos/Operações','F990':'Encerramento Bloco F',
    'M001':'Abertura Bloco M','M100':'Crédito PIS','M105':'Detalhe BC PIS',
    'M200':'Contribuição PIS','M210':'Detalhe PIS','M400':'Receita Isenta PIS',
    'M500':'Crédito COFINS','M505':'BC COFINS','M600':'COFINS Apurada',
    'M610':'Detalhe COFINS','M800':'Receita Isenta COFINS','M990':'Encerramento Bloco M',
    'P001':'Abertura Bloco P','P990':'Encerramento Bloco P',
    '1001':'Abertura Bloco 1','1100':'Processo Ref. PIS',
    '1500':'Processo Ref. COFINS','1990':'Encerramento Bloco 1',
    '9001':'Abertura Bloco 9','9900':'Registros do Arquivo',
    '9990':'Encerramento Bloco 9','9999':'Encerramento do Arquivo',
}

# ── Lógica ────────────────────────────────────────────────────────────────────

def detectar_registros(caminho):
    cont = {}
    with open(caminho, 'r', encoding='latin-1', errors='replace') as f:
        for linha in f:
            m = re.match(r'\|([A-Z0-9]+)\|', linha)
            if m:
                k = m.group(1)
                cont[k] = cont.get(k, 0) + 1
    return dict(sorted(cont.items()))


def extrair_e_enriquecer(caminho_bruto, registros_selecionados, caminho_saida,
                          caminho_ref, cb_log):
    """
    Extrai do arquivo bruto apenas as linhas dos registros em `registros_selecionados`.
    Se caminho_ref fornecido, tenta enriquecer o campo nome (col 3) via col 2 como chave.
    Gera um .txt novo com SOMENTE essas linhas.
    """
    # Monta dicionário de referência (opcional)
    ref_dict = {}   # { (registro, chave): nome }
    if caminho_ref and os.path.exists(caminho_ref):
        cb_log("Carregando referência para enriquecimento…", 'info')
        with open(caminho_ref, 'r', encoding='latin-1', errors='replace') as f:
            for linha in f:
                stripped = linha.rstrip('\n')
                m = re.match(r'\|([A-Z0-9]+)\|', stripped)
                if not m:
                    continue
                reg = m.group(1)
                if reg not in registros_selecionados:
                    continue
                p = stripped.split('|')
                if len(p) >= 4:
                    chave = p[2].strip()
                    nome  = p[3].strip()
                    if chave and nome:
                        key = (reg, chave)
                        if key not in ref_dict or len(nome) > len(ref_dict[key]):
                            ref_dict[key] = nome
        cb_log(f"  → {len(ref_dict)} entradas de referência carregadas", '')
    else:
        cb_log("Sem arquivo de referência — extração pura.", 'info')

    # Extrai linhas
    linhas_saida = []
    contagem = {r: 0 for r in registros_selecionados}
    enriquecidos = 0

    with open(caminho_bruto, 'r', encoding='latin-1', errors='replace') as f:
        for linha in f:
            stripped = linha.rstrip('\n')
            m = re.match(r'\|([A-Z0-9]+)\|', stripped)
            if not m:
                continue
            reg = m.group(1)
            if reg not in registros_selecionados:
                continue

            contagem[reg] = contagem.get(reg, 0) + 1
            p = stripped.split('|')

            # Tenta enriquecer nome se referência disponível
            if len(p) >= 4 and ref_dict:
                chave = p[2].strip()
                nome_atual = p[3].strip()
                nome_ref   = ref_dict.get((reg, chave), '')
                if nome_ref and len(nome_ref) > len(nome_atual):
                    p[3] = nome_ref
                    linha = '|'.join(p) + '\n'
                    enriquecidos += 1

            linhas_saida.append(linha)

    # Salva
    with open(caminho_saida, 'w', encoding='latin-1', errors='replace') as f:
        f.writelines(linhas_saida)

    # Log resumo
    cb_log("", '')
    cb_log("── Resultado ──────────────────────────────", 'info')
    for reg in registros_selecionados:
        qtd = contagem.get(reg, 0)
        cb_log(f"  |{reg}|  →  {qtd} linhas extraídas", 'ok' if qtd else 'warn')
    cb_log(f"  Nomes enriquecidos: {enriquecidos}", '')
    cb_log(f"  Total de linhas no arquivo de saída: {len(linhas_saida)}", '')
    cb_log(f"  Salvo em: {caminho_saida}", 'info')

    return contagem, enriquecidos


# ── App ───────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SPED — Extrator de Registros")
        self.geometry("1000x740")
        self.minsize(860, 620)
        self.configure(bg=BG)
        self.resizable(True, True)

        # Estado
        self.v_bruto  = tk.StringVar()
        self.v_ref    = tk.StringVar()
        self.v_saida  = tk.StringVar()
        self.registros_detectados = {}     # {reg: qtd}
        self.checks = {}                   # {reg: BooleanVar}

        self._estilo()
        self._ui()

    # ── Estilo ───────────────────────────────────────────────────────────────
    def _estilo(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=BG, foreground=TEXT, font=FN)
        s.configure('TCheckbutton', background=BG3, foreground=TEXT,
                    font=FN, focuscolor='')
        s.map('TCheckbutton', background=[('active', BG4)])
        s.configure('TNotebook', background=BG, borderwidth=0)
        s.configure('TNotebook.Tab', background=BG2, foreground=TEXT2,
                    font=FN, padding=(16, 7))
        s.map('TNotebook.Tab',
              background=[('selected', BG3)],
              foreground=[('selected', TEXT)])
        s.configure('Treeview', background=BG3, foreground=TEXT,
                    fieldbackground=BG3, rowheight=24, font=FMO)
        s.configure('Treeview.Heading', background=BG2, foreground=ACCENT,
                    font=FNB, relief='flat')
        s.map('Treeview',
              background=[('selected', SEL)],
              foreground=[('selected', TEXT)])
        s.configure('TProgressbar', troughcolor=BG3,
                    background=ACCENT, thickness=4)
        s.configure('TScrollbar', background=BG3, troughcolor=BG2,
                    arrowcolor=TEXT2, borderwidth=0)

    # ── UI ───────────────────────────────────────────────────────────────────
    def _ui(self):
        # Header
        hdr = tk.Frame(self, bg=BG2, height=56)
        hdr.pack(fill='x')
        hdr.pack_propagate(False)
        tk.Label(hdr, text="◈", font=("Segoe UI", 18), bg=BG2, fg=ACCENT
                 ).pack(side='left', padx=(18,6), pady=10)
        tk.Label(hdr, text="SPED Extrator de Registros",
                 font=FNH, bg=BG2, fg=TEXT).pack(side='left', pady=14)
        tk.Label(hdr, text="  PIS / COFINS",
                 font=FNS, bg=BG2, fg=TEXT2).pack(side='left', pady=18)

        # Notebook
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill='both', expand=True, padx=10, pady=(8, 6))

        self.t1 = ttk.Frame(self.nb)
        self.t2 = ttk.Frame(self.nb)
        self.t3 = ttk.Frame(self.nb)
        self.nb.add(self.t1, text='  ①  Arquivos  ')
        self.nb.add(self.t2, text='  ②  Selecionar Registros  ')
        self.nb.add(self.t3, text='  ③  Log  ')

        self._aba_arquivos()
        self._aba_selecao()
        self._aba_log()

    # ── Aba 1 — Arquivos ─────────────────────────────────────────────────────
    def _aba_arquivos(self):
        t = self.t1

        def bloco(titulo, pady_top=16):
            wrap = tk.Frame(t, bg=BG)
            wrap.pack(fill='x', padx=20, pady=(pady_top, 0))
            tk.Label(wrap, text=titulo, font=FNB, bg=BG, fg=ACCENT
                     ).pack(anchor='w', pady=(0, 4))
            box = tk.Frame(wrap, bg=BG2)
            box.pack(fill='x')
            tk.Frame(box, bg=ACCENT, height=2).pack(fill='x')
            return box

        # Arquivos
        b1 = bloco("Arquivos")
        self._linha_arquivo(b1, "Arquivo SPED (bruto):",
                            self.v_bruto, salvar=False, obrig=True)
        self._linha_arquivo(b1, "Arquivo de Referência (opcional — para enriquecer nomes):",
                            self.v_ref,   salvar=False, obrig=False)
        self._linha_arquivo(b1, "Arquivo de Saída:",
                            self.v_saida, salvar=True,  obrig=True)

        # Instrução
        b2 = bloco("Como usar", pady_top=20)
        inst = tk.Frame(b2, bg=BG2, padx=18, pady=14)
        inst.pack(fill='x')
        passos = [
            ("1", "Selecione o arquivo SPED bruto (.txt)"),
            ("2", "Opcional: selecione um arquivo de referência para enriquecer nomes"),
            ("3", "Defina onde salvar o arquivo de saída"),
            ("4", 'Clique em "Detectar Registros" → vai para aba ②'),
            ("5", "Marque os registros que quer extrair (ex: |0150|, |0200|)"),
            ("6", 'Clique em "Gerar Arquivo" — o resultado terá SÓ as linhas marcadas'),
        ]
        for num, txt in passos:
            row = tk.Frame(inst, bg=BG2)
            row.pack(fill='x', pady=2)
            tk.Label(row, text=num, font=FNB, bg=ACCENT, fg='white',
                     width=2, anchor='center').pack(side='left', padx=(0,10))
            tk.Label(row, text=txt, font=FN, bg=BG2, fg=TEXT,
                     anchor='w').pack(side='left')

        # Botões
        bf = tk.Frame(t, bg=BG)
        bf.pack(fill='x', padx=20, pady=20)

        self.btn_detectar = self._botao(bf, "🔍  Detectar Registros",
                                        self._detectar, cor=BG2, fg=TEXT)
        self.btn_detectar.pack(side='left')

        self.progress = ttk.Progressbar(bf, mode='indeterminate', length=200)
        self.progress.pack(side='left', padx=(16, 0))

    def _linha_arquivo(self, parent, label, var, salvar, obrig):
        row = tk.Frame(parent, bg=BG2, padx=16, pady=8)
        row.pack(fill='x')

        lbl_frame = tk.Frame(row, bg=BG2)
        lbl_frame.pack(fill='x', pady=(0, 4))
        tk.Label(lbl_frame, text=label, font=FN, bg=BG2, fg=TEXT).pack(side='left')
        if obrig:
            tk.Label(lbl_frame, text=" *", font=FNB, bg=BG2, fg=DANGER).pack(side='left')

        inp = tk.Frame(row, bg=BG2)
        inp.pack(fill='x')
        entry = tk.Entry(inp, textvariable=var, bg=BG3, fg=TEXT,
                         insertbackground=TEXT, font=FMO,
                         relief='flat', bd=6)
        entry.pack(side='left', fill='x', expand=True, padx=(0, 8))

        cmd = (lambda v=var: self._salvar(v)) if salvar else (lambda v=var: self._abrir(v))
        tk.Button(inp, text=" … ", command=cmd,
                  bg=BG4, fg=ACCENT, font=FNB, relief='flat',
                  padx=10, cursor='hand2',
                  activebackground=BORDER, activeforeground='white'
                  ).pack(side='left')

    # ── Aba 2 — Seleção de registros ─────────────────────────────────────────
    def _aba_selecao(self):
        t = self.t2

        # Toolbar
        tb = tk.Frame(t, bg=BG2, pady=8, padx=14)
        tb.pack(fill='x')
        tk.Label(tb, text="Marque os registros que deseja extrair:",
                 font=FNB, bg=BG2, fg=TEXT).pack(side='left')
        self._botao(tb, "Marcar Todos",    self._marcar_todos,   BG3, TEXT2).pack(side='right', padx=(4,0))
        self._botao(tb, "Desmarcar Todos", self._desmarcar_todos, BG3, TEXT2).pack(side='right', padx=(4,0))

        tk.Frame(t, bg=BORDER, height=1).pack(fill='x')

        # Área de checkboxes com scroll
        outer = tk.Frame(t, bg=BG)
        outer.pack(fill='both', expand=True, padx=14, pady=(10, 0))

        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)

        self.check_frame = tk.Frame(canvas, bg=BG)
        self.check_win = canvas.create_window((0,0), window=self.check_frame,
                                               anchor='nw')

        def _on_resize(e):
            canvas.itemconfig(self.check_win, width=e.width)
        canvas.bind('<Configure>', _on_resize)

        def _on_scroll(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), 'units')
        canvas.bind_all('<MouseWheel>', _on_scroll)

        self.check_frame.bind('<Configure>',
            lambda e: canvas.configure(scrollregion=canvas.bbox('all')))

        self.canvas_reg = canvas

        tk.Label(t, text="Nenhum registro detectado ainda. Use '🔍 Detectar Registros' na aba ①.",
                 font=FNS, bg=BG, fg=TEXT2).pack(pady=4)
        self.label_dica = t.winfo_children()[-1]

        # Botão gerar
        bf = tk.Frame(t, bg=BG)
        bf.pack(fill='x', padx=14, pady=12)

        tk.Label(bf, text="", bg=BG).pack(side='left', fill='x', expand=True)

        self.lbl_selecionados = tk.Label(bf, text="0 registros selecionados",
                                          font=FNS, bg=BG, fg=TEXT2)
        self.lbl_selecionados.pack(side='left', padx=(0,16))

        self.btn_gerar = self._botao(bf, "▶  Gerar Arquivo",
                                     self._gerar, cor=ACCENT, fg='white',
                                     grande=True)
        self.btn_gerar.pack(side='right')

    # ── Aba 3 — Log ──────────────────────────────────────────────────────────
    def _aba_log(self):
        t = self.t3
        hdr = tk.Frame(t, bg=BG)
        hdr.pack(fill='x', padx=14, pady=(10, 4))
        tk.Label(hdr, text="Log de Processamento", font=FNB,
                 bg=BG, fg=TEXT).pack(side='left')
        self._botao(hdr, "Limpar", self._limpar_log, BG2, TEXT2).pack(side='right')

        self.log = scrolledtext.ScrolledText(
            t, bg=BG3, fg=TEXT, font=FMO, relief='flat',
            insertbackground=TEXT, wrap='word', state='disabled',
            selectbackground=SEL)
        self.log.pack(fill='both', expand=True, padx=14, pady=(0,14))
        self.log.tag_configure('ok',   foreground=SUCCESS)
        self.log.tag_configure('info', foreground=ACCENT2)
        self.log.tag_configure('warn', foreground=WARN)
        self.log.tag_configure('err',  foreground=DANGER)
        self.log.tag_configure('dim',  foreground=TEXT2)

    # ── Helpers UI ───────────────────────────────────────────────────────────
    def _botao(self, parent, texto, cmd, cor, fg, grande=False):
        font = FNH if grande else FNB
        pad  = (22, 10) if grande else (12, 6)
        b = tk.Button(parent, text=texto, command=cmd,
                      bg=cor, fg=fg, font=font, relief='flat',
                      padx=pad[0], pady=pad[1], cursor='hand2',
                      activebackground=BG4, activeforeground=TEXT)
        if cor == ACCENT:
            b.configure(activebackground='#6ba3ff')
        return b

    def _abrir(self, var):
        p = filedialog.askopenfilename(
            title="Selecionar arquivo",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")])
        if p:
            var.set(p)
            if var is self.v_bruto:
                base = os.path.splitext(p)[0]
                self.v_saida.set(base + '_extraido.txt')

    def _salvar(self, var):
        p = filedialog.asksaveasfilename(
            title="Salvar como", defaultextension='.txt',
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")])
        if p:
            var.set(p)

    def _log(self, msg, tag=''):
        def _do():
            self.log.configure(state='normal')
            ts = datetime.datetime.now().strftime('%H:%M:%S')
            self.log.insert('end', f'[{ts}]  ', 'dim')
            self.log.insert('end', msg + '\n', tag)
            self.log.configure(state='disabled')
            self.log.see('end')
        self.after(0, _do)

    def _limpar_log(self):
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')

    def _atualizar_contador(self):
        n = sum(1 for v in self.checks.values() if v.get())
        self.lbl_selecionados.configure(
            text=f"{n} registro{'s' if n!=1 else ''} selecionado{'s' if n!=1 else ''}",
            fg=ACCENT if n > 0 else TEXT2)

    # ── Detectar ─────────────────────────────────────────────────────────────
    def _detectar(self):
        bruto = self.v_bruto.get().strip()
        if not bruto or not os.path.exists(bruto):
            messagebox.showwarning("Atenção", "Selecione o Arquivo SPED (bruto) na aba ①.")
            return

        self.progress.start(10)
        self.btn_detectar.configure(state='disabled')

        def _work():
            try:
                cont = detectar_registros(bruto)
                self.after(0, lambda: self._montar_checks(cont))
                self._log(f"Detectados {len(cont)} tipos de registro em '{os.path.basename(bruto)}'", 'info')
                self.after(0, lambda: self.nb.select(1))
            except Exception as e:
                self._log(f"Erro ao detectar: {e}", 'err')
            finally:
                self.after(0, self.progress.stop)
                self.after(0, lambda: self.btn_detectar.configure(state='normal'))
        threading.Thread(target=_work, daemon=True).start()

    def _montar_checks(self, cont):
        self.registros_detectados = cont
        self.checks = {}

        # Limpa frame
        for w in self.check_frame.winfo_children():
            w.destroy()

        self.label_dica.configure(text="")

        # Grid: 3 colunas
        COLS = 3
        regs = list(cont.items())
        for idx, (reg, qtd) in enumerate(regs):
            row_i = idx // COLS
            col_i = idx % COLS

            cell = tk.Frame(self.check_frame, bg=BG3,
                            bd=0, padx=10, pady=8)
            cell.grid(row=row_i, column=col_i, padx=6, pady=4, sticky='nsew')
            self.check_frame.columnconfigure(col_i, weight=1)

            var = tk.BooleanVar(value=False)
            self.checks[reg] = var

            # Checkbox grande
            cb = tk.Checkbutton(
                cell,
                variable=var,
                command=self._atualizar_contador,
                bg=BG3, activebackground=BG4,
                selectcolor=ACCENT, cursor='hand2',
                relief='flat', bd=0)
            cb.pack(side='left', padx=(0, 8))

            info = tk.Frame(cell, bg=BG3)
            info.pack(side='left', fill='x', expand=True)

            # Registro em destaque
            tk.Label(info, text=f"|{reg}|", font=("Consolas", 11, "bold"),
                     bg=BG3, fg=ACCENT, cursor='hand2').pack(anchor='w')

            desc = DESC_REG.get(reg, '—')
            tk.Label(info, text=desc, font=FNS, bg=BG3, fg=TEXT2).pack(anchor='w')

            # Badge quantidade
            badge = tk.Label(cell, text=f"{qtd:,}",
                              font=FNS, bg=BG4, fg=ACCENT2,
                              padx=6, pady=2)
            badge.pack(side='right', anchor='ne')

            # Clique na célula inteira seleciona
            def _toggle(e, v=var):
                v.set(not v.get())
                self._atualizar_contador()
            for w in [cell, info, badge]:
                w.bind('<Button-1>', _toggle)

        self._atualizar_contador()

    def _marcar_todos(self):
        for v in self.checks.values():
            v.set(True)
        self._atualizar_contador()

    def _desmarcar_todos(self):
        for v in self.checks.values():
            v.set(False)
        self._atualizar_contador()

    # ── Gerar ────────────────────────────────────────────────────────────────
    def _gerar(self):
        bruto = self.v_bruto.get().strip()
        ref   = self.v_ref.get().strip()
        saida = self.v_saida.get().strip()

        selecionados = [r for r, v in self.checks.items() if v.get()]

        erros = []
        if not bruto:                   erros.append("Arquivo SPED não selecionado")
        elif not os.path.exists(bruto): erros.append(f"Arquivo não encontrado:\n{bruto}")
        if not saida:                   erros.append("Defina o Arquivo de Saída")
        if not selecionados:            erros.append("Marque pelo menos um registro na aba ②")
        if erros:
            messagebox.showerror("Atenção", "\n\n".join(erros))
            return

        self.btn_gerar.configure(state='disabled', text='Gerando…')
        self.progress.start(8)
        self.nb.select(2)

        regs_str = ", ".join(f"|{r}|" for r in selecionados)
        self._log(f"Iniciando extração de: {regs_str}", 'info')

        ref_path = ref if ref and os.path.exists(ref) else None

        def _work():
            try:
                cont, enrich = extrair_e_enriquecer(
                    bruto, set(selecionados), saida, ref_path, self._log)
                total_linhas = sum(cont.values())
                self.after(0, lambda: messagebox.showinfo(
                    "Arquivo Gerado!",
                    f"Extração concluída!\n\n"
                    + "\n".join(f"  |{r}|  →  {cont.get(r,0):,} linhas" for r in selecionados)
                    + f"\n\nTotal: {total_linhas:,} linhas\n"
                    + (f"Nomes enriquecidos: {enrich}\n" if enrich else "")
                    + f"\nSalvo em:\n{saida}"))
            except Exception as e:
                self._log(f"ERRO: {e}", 'err')
                self.after(0, lambda: messagebox.showerror("Erro", str(e)))
            finally:
                self.after(0, self._fim_gerar)

        threading.Thread(target=_work, daemon=True).start()

    def _fim_gerar(self):
        self.progress.stop()
        self.btn_gerar.configure(state='normal', text='▶  Gerar Arquivo')


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    App().mainloop()