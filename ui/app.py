"""
app.py

Interface gráfica do compilador utilizando Streamlit.

Responsabilidades:
- Receber entrada do usuário (texto ou arquivo)
- Acionar os serviços de análise léxica e sintática
- Exibir tokens e erros de forma visual (tabelas)
- Permitir exportação dos resultados em CSV

IMPORTANTE:
Este módulo NÃO contém lógica de compilador.
Toda a lógica está encapsulada em:
- services.lexical_services
- compiler.parser

Arquitetura:
UI (Streamlit) → Services → Core (Lexer/Parser)
"""

from io import StringIO
import streamlit as st
import pandas as pd
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from compiler.core.errors import ScannerError
from services.lexical_services import analyze_lexical
from compiler.analysis.parser import Parser
from compiler.analysis.grammar import GRAMMAR
from compiler.codegen.mepa_generetor import MepaGenerator
from compiler.codegen.mepa_interpreter import MepaInterpreter
# =========================
# Helpers (APENAS UI)
# =========================

def tokens_to_dataframe(tokens):
    """
    Converte uma lista de tokens em um DataFrame do pandas.

    Parâmetros:
        tokens (list[Token]): Lista de tokens gerados pelo lexer.

    Retorno:
        pandas.DataFrame: Estrutura tabular para exibição no Streamlit.
    """
    return pd.DataFrame([
        {
            "Token": t.type.name,
            "Descrição": t.type.value,
            "Lexema": t.value,
            "Linha": t.line,
            "Coluna Inicial": t.column,
            "Coluna Final": t.end_column,
        }
        for t in tokens
    ])


def symbols_to_dataframe(symbols):
    """
    Converte a Tabela de Símbolos Semântica em um DataFrame do pandas.

    Parâmetros:
        symbols (list[SymbolEntry]): Lista de símbolos semânticos.

    Retorno:
        pandas.DataFrame: Estrutura tabular para exibição no Streamlit.
    """
    return pd.DataFrame([
        {
            "Cadeia (Lexema)": s.cadeia,
            "Categoria": s.categoria,
            "Tipo": s.tipo if s.tipo else "-",
            "Escopo (Nível)": s.escopo,
            "Linha": s.linha,
            "Coluna": s.coluna,
            "Utilizada": "Sim" if s.utilizada else "Não",
        }
        for s in symbols
    ])


def load_file(file):
    """
    Lê o conteúdo de um arquivo carregado pelo Streamlit.

    Parâmetros:
        file: Arquivo recebido pelo st.file_uploader

    Retorno:
        str: Conteúdo do arquivo em formato texto
    """
    return StringIO(file.getvalue().decode("utf-8")).read()


# =========================
# UI PRINCIPAL
# =========================

st.markdown("<h1 style='text-align: center;'>Compilador</h1>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Analisador Léxico", "Analisador Sintático/Semântico", "Conjuntos LALG"])


# =========================
# TAB 1 - ANÁLISE LÉXICA
# =========================

with tab1:
    st.markdown("<h2 style='text-align: center;'>Analisador Léxico</h2>", unsafe_allow_html=True)

    # Inicialização do estado
    if 'df' not in st.session_state:
        st.session_state['df'] = pd.DataFrame()

    if 'text_area' not in st.session_state:
        st.session_state['text_area'] = """program exemplo;
var x, y: int;
begin
x := 10;
y := 20;
write(x + y)
end."""

    # Upload de arquivo
    file = st.file_uploader("Carregar código LALG", type=['txt'], max_upload_size=1)

    if file:
        st.session_state['text_area'] = load_file(file)

    # Entrada manual
    text = st.text_area("Código LALG:", value=st.session_state['text_area'], key=1)

    # Botão centralizado
    _, _, col, _, _ = st.columns(5)
    run = col.button("Analisar", icon=":material/check:")

    # Execução da análise léxica
    if run:
        try:
            result = analyze_lexical(text)

            tokens = result["tokens"]
            errors = result["errors"]

            # Exibição de erros léxicos
            if errors:
                st.error("Erros encontrados:")
                st.dataframe(pd.DataFrame(errors))

            # Conversão para tabela
            df = tokens_to_dataframe(tokens)

            st.session_state['df'] = df
            st.session_state['has_errors'] = result["has_errors"]

        except ScannerError as e:
            st.error(str(e))

    # Exibição dos resultados
    if not st.session_state['df'].empty:
        if st.session_state.get('has_errors'):
            st.warning("A análise léxica foi concluída com erros.")
        else:
            st.success("Análise léxica concluída com sucesso.")

        st.dataframe(st.session_state['df'])

        # Download CSV
        st.download_button(
            label="Baixar CSV",
            data=st.session_state['df'].to_csv(index=False).encode("utf-8"),
            file_name="lexico.csv"
        )


# =========================
# TAB 2 - ANÁLISE SINTÁTICA
# =========================
with tab2:
    st.markdown(
        "<h2 style='text-align: center;'>Analisador Sintático e Semântico</h2>",
        unsafe_allow_html=True
    )

    # ==========================================================
    # Código exemplo
    # ==========================================================

    sample = """program exemplo;
var x, y: int;
begin
x := 10;
y := 20;
write(x + y)
end."""

    # ==========================================================
    # Inicialização do estado
    # ==========================================================

    if 'df2' not in st.session_state:
        st.session_state['df2'] = pd.DataFrame()

    if 'df_symbols' not in st.session_state:
        st.session_state['df_symbols'] = pd.DataFrame()

    if 'parser_errors' not in st.session_state:
        st.session_state['parser_errors'] = []

    if 'mepa_code' not in st.session_state:
        st.session_state['mepa_code'] = []

    if 'mepa_error' not in st.session_state:
        st.session_state['mepa_error'] = None

    if 'mepa_output' not in st.session_state:
        st.session_state['mepa_output'] = None

    if 'text_area2' not in st.session_state:
        st.session_state['text_area2'] = sample

    # ==========================================================
    # Upload de arquivo
    # ==========================================================

    file = st.file_uploader(
        "Carregar código",
        type=['txt'],
        max_upload_size=1,
        key="parser_file"
    )

    if file:
        st.session_state['text_area2'] = load_file(file)

    # ==========================================================
    # Entrada manual
    # ==========================================================

    text = st.text_area(
        "Código LALG:",
        value=st.session_state['text_area2'],
        key="lalg_code"
    )

    # ==========================================================
    # Botão de análise
    # ==========================================================

    _, _, col, _, _ = st.columns(5)

    run = col.button(
        "Analisar",
        key=2,
        icon=":material/check:"
    )

    # ==========================================================
    # ANÁLISE
    # ==========================================================

    if run:

        # Limpa resultados anteriores
        st.session_state['mepa_code'] = []
        st.session_state['mepa_error'] = None
        st.session_state['mepa_output'] = None
        st.session_state['parser_errors'] = []

        try:

            # --------------------------------------------------
            # Etapa 1: análise léxica
            # --------------------------------------------------

            result = analyze_lexical(text)

            tokens = result["tokens"]
            errors = result["errors"]

            # Guarda tokens
            st.session_state['df2'] = tokens_to_dataframe(tokens)

            # Se houver erro léxico, para aqui
            if errors:

                st.error("Erros léxicos encontrados:")
                st.dataframe(pd.DataFrame(errors))

                st.session_state['parser_errors'] = []

            else:

                # --------------------------------------------------
                # Etapa 2: análise sintática + semântica
                # --------------------------------------------------

                parser = Parser(tokens)

                parser_errors = parser.parse()

                st.session_state['parser_errors'] = parser_errors

                st.session_state['df_symbols'] = symbols_to_dataframe(
                    parser.semantic_table.symbols
                )

                # --------------------------------------------------
                # Etapa 3: geração de código MEPA
                # --------------------------------------------------

                # O Parser retorna a mensagem de sucesso somente
                # quando não existem erros sintáticos/semânticos.
                analysis_success = (
                    len(parser_errors) == 1
                    and "sucesso" in parser_errors[0].lower()
                )

                if analysis_success:

                    try:

                        generator = MepaGenerator(
                            tokens=tokens,
                            semantic_table=parser.semantic_table
                        )

                        mepa_code = generator.generate()

                        st.session_state['mepa_code'] = mepa_code
                        st.session_state['mepa_error'] = None

                    except Exception as e:

                        st.session_state['mepa_code'] = []
                        st.session_state['mepa_error'] = str(e)

                else:

                    st.session_state['mepa_code'] = []
                    st.session_state['mepa_error'] = None

        except ScannerError as e:

            st.error(str(e))

    # ==========================================================
    # EXIBIÇÃO DOS RESULTADOS
    # ==========================================================

    if not st.session_state['df2'].empty:

        # ------------------------------------------------------
        # Mensagens do parser
        # ------------------------------------------------------

        if st.session_state['parser_errors']:

            for msg in st.session_state['parser_errors']:

                if "sucesso" in msg.lower():
                    st.success(msg)

                else:
                    st.error(msg)

        # ------------------------------------------------------
        # Tokens
        # ------------------------------------------------------

        st.subheader("Tokens encontrados:")

        st.dataframe(
            st.session_state['df2'],
            use_container_width=True
        )

        # ------------------------------------------------------
        # Tabela de símbolos
        # ------------------------------------------------------

        if not st.session_state['df_symbols'].empty:

            st.subheader("Tabela de Símbolos Semântica:")

            st.dataframe(
                st.session_state['df_symbols'],
                use_container_width=True
            )

        # ======================================================
        # MEPA
        # ======================================================

        if st.session_state['mepa_error']:

            st.error(
                "Erro durante a geração MEPA: "
                + st.session_state['mepa_error']
            )

        # ------------------------------------------------------
        # Código MEPA
        # ------------------------------------------------------

        if st.session_state['mepa_code']:

            st.subheader("Código MEPA")

            mepa_text = "\n".join(
                f"{i:03d}: {instruction}"
                for i, instruction
                in enumerate(st.session_state['mepa_code'])
            )

            st.code(
                mepa_text,
                language="text"
            )

            # --------------------------------------------------
            # Executar MEPA
            # --------------------------------------------------

            if st.button(
                "Executar MEPA",
                key="execute_mepa",
                icon=":material/play_arrow:"
            ):

                try:

                    interpreter = MepaInterpreter(
                        st.session_state['mepa_code']
                    )

                    output = interpreter.run()

                    st.session_state['mepa_output'] = output

                except Exception as e:

                    st.session_state['mepa_output'] = None

                    st.error(
                        f"Erro durante a execução MEPA: {e}"
                    )

        # ======================================================
        # SAÍDA DA EXECUÇÃO MEPA
        # ======================================================

        if st.session_state['mepa_output'] is not None:

            st.subheader("Saída da execução MEPA")

            st.code(
                str(st.session_state['mepa_output']),
                language="text"
            )

        # ======================================================
        # DOWNLOADS
        # ======================================================

        col1, col2 = st.columns(2)

        with col1:

            st.download_button(
                label="Baixar CSV (Tokens)",
                data=st.session_state['df2']
                    .to_csv(index=False)
                    .encode("utf-8"),
                file_name="sintatico_tokens.csv"
            )

        with col2:

            if not st.session_state['df_symbols'].empty:

                st.download_button(
                    label="Baixar CSV (Símbolos)",
                    data=st.session_state['df_symbols']
                        .to_csv(index=False)
                        .encode("utf-8"),
                    file_name="tabela_simbolos.csv"
                )

# =========================
# TAB 3 - CONJUNTOS LALG
# =========================

with tab3:
    st.markdown("<h2 style='text-align: center;'>Conjuntos FIRST, FOLLOW, CABEÇA e ÚLTIMO</h2>", unsafe_allow_html=True)
    st.write("Esta seção exibe os conjuntos LL(1) da gramática LALG, computados a partir das produções.")
    
    if st.button("Calcular Conjuntos", icon=":material/calculate:"):
        try:
            parser = Parser(tokens=[])
            
            # Calcula o follow de todos os não-terminais
            parser._follow()
            
            conjuntos_data = []
            
            for non_terminal, productions in GRAMMAR.items():
                
                # FOLLOW é por não-terminal
                follow_set = parser.follow.get(non_terminal, set())
                follow_str = "{" + ", ".join([s.name if hasattr(s, 'name') else str(s) for s in follow_set]) + "}"
                
                # O último símbolo é por não-terminal, usando a função fornecida
                ultimo_set = parser._last_symbol(non_terminal)
                ultimo_str = "{" + ", ".join([s.name if hasattr(s, 'name') else str(s) for s in ultimo_set]) + "}"
                
                for prod in productions:
                    # CABEÇA da produção específica
                    cabeca = parser._head(prod)
                    cabeca_str = cabeca.name if hasattr(cabeca, 'name') else str(cabeca)
                    
                    # FIRST
                    # Para FIRST de uma produção inteira, vamos iterar (a função _first pega um símbolo por vez)
                    nullable = True
                    first_prod = set()
                    for sym in prod:
                        first_sym = parser._first(sym)
                        first_prod |= (first_sym - {"ε"})
                        if "ε" not in first_sym:
                            nullable = False
                            break
                    if nullable:
                        first_prod.add("ε")
                        
                    first_str = "{" + ", ".join([s.name if hasattr(s, 'name') else str(s) for s in first_prod]) + "}"
                    
                    # Formatar a produção para visualização
                    prod_str = " ".join([s.name if hasattr(s, 'name') else str(s) for s in prod]) if prod else "ε"
                    
                    conjuntos_data.append({
                        "Não-Terminal": non_terminal,
                        "Produção": prod_str,
                        "FIRST": first_str,
                        "FOLLOW": follow_str,
                        "CABEÇA": cabeca_str,
                        "ÚLTIMO": ultimo_str
                    })
            
            df_conjuntos = pd.DataFrame(conjuntos_data)
            st.dataframe(df_conjuntos, use_container_width=True)
            
            # Download CSV
            st.download_button(
                label="Baixar CSV (Conjuntos)",
                data=df_conjuntos.to_csv(index=False).encode("utf-8"),
                file_name="conjuntos_lalg.csv"
            )
            
        except Exception as e:
            st.error(f"Erro ao calcular conjuntos: {e}")
# =========================