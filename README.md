# 📦 SPED PIS/COFINS — Extrator & Enriquecedor Gráfico

Aplicação desktop em **Python (Tkinter)** para extração seletiva de registros do **SPED PIS/COFINS**, com opção de enriquecimento automático de nomes a partir de um arquivo de referência.

---

## 🤖 Sobre o Desenvolvimento

> ⚠️ **Este software foi desenvolvido com auxílio de Inteligência Artificial (IA).**  
> O código foi gerado e estruturado com suporte de um modelo de IA, com posterior validação, testes e ajustes humanos.

A IA foi utilizada como ferramenta de produtividade para:

- Estruturação da interface gráfica  
- Organização da lógica de extração  
- Implementação do enriquecimento de registros  
- Melhoria visual e experiência do usuário  

A responsabilidade pelo uso, validação fiscal e adequação às normas é do usuário.

---

## 🎯 Objetivo

Permitir que o usuário:

- 🔍 Detecte automaticamente os tipos de registros existentes no arquivo SPED  
- ✅ Selecione apenas os registros desejados (ex: `|0150|`, `|0200|`, `|C100|`)  
- 📤 Gere um novo arquivo contendo **somente os registros marcados**  
- ✨ Enriqueça nomes automaticamente a partir de um arquivo de referência  

---

## 🖥️ Interface

A aplicação possui 3 abas:

### ① Arquivos
- Seleção do arquivo SPED bruto  
- Arquivo de referência (opcional)  
- Definição do arquivo de saída  

### ② Selecionar Registros
- Lista dinâmica de todos os registros encontrados  
- Contagem automática por tipo  
- Marcar / Desmarcar todos  

### ③ Log
- Log detalhado de execução  
- Contagem de registros extraídos  
- Quantidade de nomes enriquecidos  

---

## ⚙️ Requisitos

- Python **3.8+**  
- Tkinter (já incluso na instalação padrão do Python)  
- Windows, Linux ou macOS  

---

## 🚀 Como Executar

```bash
python sped_enriquecedor.py
