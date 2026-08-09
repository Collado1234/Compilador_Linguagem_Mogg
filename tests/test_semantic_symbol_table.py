"""Testes unitários para a SemanticSymbolTable."""

# pyrefly: ignore [missing-import]
import pytest
from compiler.core.token_type import TokenType
from compiler.tables.semantic_symbol_table import SemanticSymbolTable


class TestInserirEBuscar:
    """Testes de inserção e busca básica."""

    def test_inserir_e_buscar_variavel(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)

        resultado = tabela.buscar("x")
        assert resultado is not None
        assert resultado.cadeia == "x"
        assert resultado.categoria == "var"
        assert resultado.tipo == "int"
        assert resultado.escopo == 0
        assert resultado.utilizada is False
        assert resultado.valor is None

    def test_buscar_inexistente_retorna_none(self):
        tabela = SemanticSymbolTable()
        assert tabela.buscar("y") is None

    def test_inserir_multiplas_variaveis(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("a", TokenType.IDENTIFIER, "var", "int", 1, 1)
        tabela.inserir("b", TokenType.IDENTIFIER, "var", "boolean", 2, 1)

        assert tabela.buscar("a") is not None
        assert tabela.buscar("b") is not None
        assert tabela.buscar("a").tipo == "int"
        assert tabela.buscar("b").tipo == "boolean"


class TestAninhamentoMaisProximo:
    """Testes da regra do aninhamento mais próximo."""

    def test_busca_retorna_escopo_mais_interno(self):
        tabela = SemanticSymbolTable()
        # Nível 0: x do tipo int
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)
        # Entra no escopo do procedimento
        tabela.entrar_escopo()
        # Nível 1: x do tipo boolean (mesmo nome, escopo diferente)
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "boolean", 5, 1)

        resultado = tabela.buscar("x")
        assert resultado is not None
        assert resultado.tipo == "boolean"  # Deve retornar o do nível 1
        assert resultado.escopo == 1

    def test_apos_sair_escopo_busca_retorna_externo(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)

        tabela.entrar_escopo()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "boolean", 5, 1)
        tabela.sair_escopo()

        resultado = tabela.buscar("x")
        assert resultado is not None
        assert resultado.tipo == "int"  # Agora só resta o do nível 0
        assert resultado.escopo == 0


class TestBuscarNoEscopo:
    """Testes de busca restrita ao escopo atual."""

    def test_encontra_duplicata_no_mesmo_escopo(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)

        resultado = tabela.buscar_no_escopo("x")
        assert resultado is not None
        assert resultado.cadeia == "x"

    def test_nao_encontra_de_outro_escopo(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)

        tabela.entrar_escopo()
        resultado = tabela.buscar_no_escopo("x")
        assert resultado is None  # x está no nível 0, estamos no nível 1


class TestControleDeEscopo:
    """Testes de entrar/sair escopo e remoção."""

    def test_entrar_escopo_incrementa_nivel(self):
        tabela = SemanticSymbolTable()
        assert tabela.nivel == 0

        tabela.entrar_escopo()
        assert tabela.nivel == 1

        tabela.entrar_escopo()
        assert tabela.nivel == 2

    def test_sair_escopo_remove_variaveis_locais(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("global", TokenType.IDENTIFIER, "var", "int", 1, 1)

        tabela.entrar_escopo()
        tabela.inserir("local", TokenType.IDENTIFIER, "var", "boolean", 3, 1)

        # Ambas devem existir
        assert tabela.buscar("global") is not None
        assert tabela.buscar("local") is not None

        tabela.sair_escopo()

        # Variável local removida, global mantida
        assert tabela.buscar("global") is not None
        assert tabela.buscar("local") is None
        assert tabela.nivel == 0

    def test_sair_escopo_mantem_parametros(self):
        """ATENÇÃO CRÍTICA (SPECS.md §2): parâmetros devem ser mantidos."""
        tabela = SemanticSymbolTable()

        tabela.entrar_escopo()
        tabela.inserir("param1", TokenType.IDENTIFIER, "parametro", "int", 2, 1)
        tabela.inserir("local1", TokenType.IDENTIFIER, "var", "boolean", 3, 1)

        tabela.sair_escopo()

        # Parâmetro mantido, variável local removida
        assert tabela.buscar("param1") is not None
        assert tabela.buscar("local1") is None


class TestFlagUtilizada:
    """Testes de marcação de uso e obtenção de não utilizadas."""

    def test_marcar_utilizada(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 1, 1)

        assert tabela.buscar("x").utilizada is False
        tabela.marcar_utilizada("x")
        assert tabela.buscar("x").utilizada is True

    def test_marcar_utilizada_inexistente_nao_falha(self):
        tabela = SemanticSymbolTable()
        # Não deve lançar exceção
        tabela.marcar_utilizada("nao_existe")

    def test_obter_nao_utilizadas(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("a", TokenType.IDENTIFIER, "var", "int", 1, 1)
        tabela.inserir("b", TokenType.IDENTIFIER, "var", "boolean", 2, 1)
        tabela.inserir("c", TokenType.IDENTIFIER, "var", "int", 3, 1)

        tabela.marcar_utilizada("a")  # Só 'a' é utilizada

        nao_utilizadas = tabela.obter_nao_utilizadas()
        nomes = [s.cadeia for s in nao_utilizadas]

        assert "a" not in nomes
        assert "b" in nomes
        assert "c" in nomes

    def test_obter_nao_utilizadas_exclui_programa(self):
        tabela = SemanticSymbolTable()
        tabela.inserir("meu_programa", TokenType.IDENTIFIER, "programa", None, 1, 1)
        tabela.inserir("x", TokenType.IDENTIFIER, "var", "int", 2, 1)

        nao_utilizadas = tabela.obter_nao_utilizadas()
        nomes = [s.cadeia for s in nao_utilizadas]

        assert "meu_programa" not in nomes  # Programa é excluído
        assert "x" in nomes


class TestIntegracaoParser:
    """Testes de integração da tabela com o parser via tokens reais."""

    def _make_tokens(self, *pairs) -> list:
        """Helper: cria lista de Token a partir de pares (tipo, valor)."""
        from compiler.core.token import Token
        tokens = []
        for i, (t, v) in enumerate(pairs):
            tokens.append(Token(type=t, value=v, line=i+1, column=1))
        tokens.append(Token(type=TokenType.EOF, value="", line=len(pairs)+1, column=1))
        return tokens

    def test_programa_simples_sem_erros(self):
        """program teste; begin end."""
        from compiler.analysis.parser import Parser
        tokens = self._make_tokens(
            (TokenType.KW_PROGRAM, "program"),
            (TokenType.IDENTIFIER, "teste"),
            (TokenType.SEMICOLON, ";"),
            (TokenType.KW_BEGIN, "begin"),
            (TokenType.KW_END, "end"),
            (TokenType.DOT, "."),
        )
        parser = Parser(tokens)
        erros = parser.parse()
        # Sem erros sintáticos nem semânticos (programa é excluído de 'não utilizadas')
        assert erros == ["Análise sintática concluída com sucesso!"]

    def test_variavel_nao_declarada_gera_erro(self):
        """program t; begin x := 1 end."""
        from compiler.analysis.parser import Parser
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_BEGIN, "begin", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 3, 1),
            Token(TokenType.OP_ASSIGN, ":=", 3, 3),
            Token(TokenType.INTEGER, "1", 3, 6),
            Token(TokenType.KW_END, "end", 4, 1),
            Token(TokenType.DOT, ".", 4, 4),
            Token(TokenType.EOF, "", 4, 5),
        ]
        parser = Parser(tokens)
        erros = parser.parse()
        assert any("'x' não declarado" in e for e in erros)

    def test_variavel_declarada_e_utilizada_sem_erro(self):
        """program t; var x : int; begin x := 1 end."""
        from compiler.analysis.parser import Parser
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 2, 5),
            Token(TokenType.COLON, ":", 2, 7),
            Token(TokenType.KW_INT, "int", 2, 9),
            Token(TokenType.SEMICOLON, ";", 2, 12),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.INTEGER, "1", 4, 6),
            Token(TokenType.KW_END, "end", 5, 1),
            Token(TokenType.DOT, ".", 5, 4),
            Token(TokenType.EOF, "", 5, 5),
        ]
        parser = Parser(tokens)
        erros = parser.parse()
        assert erros == ["Análise sintática concluída com sucesso!"]

    def test_variavel_declarada_nao_utilizada_gera_warning(self):
        """program t; var x : int; begin end."""
        from compiler.analysis.parser import Parser
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 2, 5),
            Token(TokenType.COLON, ":", 2, 7),
            Token(TokenType.KW_INT, "int", 2, 9),
            Token(TokenType.SEMICOLON, ";", 2, 12),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
            Token(TokenType.KW_END, "end", 3, 7),
            Token(TokenType.DOT, ".", 3, 10),
            Token(TokenType.EOF, "", 3, 11),
        ]
        parser = Parser(tokens)
        erros = parser.parse()
        assert any("'x' declarado mas nunca utilizado" in e for e in erros)

    def test_duplicata_no_mesmo_escopo_gera_erro(self):
        """program t; var x, x : int; begin end."""
        from compiler.analysis.parser import Parser
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 2, 5),
            Token(TokenType.COMMA, ",", 2, 6),
            Token(TokenType.IDENTIFIER, "x", 2, 8),
            Token(TokenType.COLON, ":", 2, 10),
            Token(TokenType.KW_INT, "int", 2, 12),
            Token(TokenType.SEMICOLON, ";", 2, 15),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
            Token(TokenType.KW_END, "end", 3, 7),
            Token(TokenType.DOT, ".", 3, 10),
            Token(TokenType.EOF, "", 3, 11),
        ]
        parser = Parser(tokens)
        erros = parser.parse()
        assert any("'x' já declarado neste escopo" in e for e in erros)


class TestFase2Semantica:
    """Testes das verificações semânticas completas (Fase 2)."""

    def _parse_tokens(self, token_list):
        """Helper: cria parser e executa."""
        from compiler.analysis.parser import Parser
        from compiler.core.token import Token
        tokens = token_list + [Token(TokenType.EOF, "", 99, 1)]
        parser = Parser(tokens)
        return parser.parse()

    def _programa_com_var_e_cmd(self, var_tipo, cmd_tokens):
        """Helper: program t; var x : <tipo>; begin <cmd_tokens> end."""
        from compiler.core.token import Token
        base = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 2, 5),
            Token(TokenType.COLON, ":", 2, 7),
            Token(var_tipo, var_tipo.value, 2, 9),
            Token(TokenType.SEMICOLON, ";", 2, 15),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
        ] + cmd_tokens + [
            Token(TokenType.KW_END, "end", 10, 1),
            Token(TokenType.DOT, ".", 10, 4),
        ]
        return self._parse_tokens(base)

    # ── Fase 2A: Propagação de tipos ──────────────────────────────

    def test_atribuicao_int_com_int_ok(self):
        """program t; var x : int; begin x := 1 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.INTEGER, "1", 4, 6),
        ])
        assert erros == ["Análise sintática concluída com sucesso!"]

    def test_atribuicao_boolean_com_boolean_ok(self):
        """program t; var x : boolean; begin x := true end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_BOOLEAN, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.KW_TRUE, "true", 4, 6),
        ])
        assert erros == ["Análise sintática concluída com sucesso!"]

    # ── Fase 2B: Checagem de tipos na atribuição ──────────────────

    def test_atribuicao_int_com_boolean_erro(self):
        """program t; var x : int; begin x := true end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.KW_TRUE, "true", 4, 6),
        ])
        assert any("Tipos incompatíveis na atribuição" in e for e in erros)

    def test_atribuicao_boolean_com_int_erro(self):
        """program t; var x : boolean; begin x := 1 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_BOOLEAN, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.INTEGER, "1", 4, 6),
        ])
        assert any("Tipos incompatíveis na atribuição" in e for e in erros)

    # ── Fase 2C: Restrição de categoria em fator ──────────────────

    def test_usar_procedimento_como_variavel_erro(self):
        """program t; procedure p; begin end; begin x := p end.
        (usando nome de procedimento como se fosse variável)"""
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "x", 2, 5),
            Token(TokenType.COLON, ":", 2, 7),
            Token(TokenType.KW_INT, "int", 2, 9),
            Token(TokenType.SEMICOLON, ";", 2, 12),
            Token(TokenType.KW_PROCEDURE, "procedure", 3, 1),
            Token(TokenType.IDENTIFIER, "p", 3, 11),
            Token(TokenType.SEMICOLON, ";", 3, 12),
            Token(TokenType.KW_BEGIN, "begin", 4, 1),
            Token(TokenType.KW_END, "end", 4, 7),
            Token(TokenType.SEMICOLON, ";", 4, 10),
            Token(TokenType.KW_BEGIN, "begin", 5, 1),
            Token(TokenType.IDENTIFIER, "x", 6, 1),
            Token(TokenType.OP_ASSIGN, ":=", 6, 3),
            Token(TokenType.IDENTIFIER, "p", 6, 6),
            Token(TokenType.KW_END, "end", 7, 1),
            Token(TokenType.DOT, ".", 7, 4),
        ]
        erros = self._parse_tokens(tokens)
        assert any("não é variável nem parâmetro" in e for e in erros)

    # ── Fase 2D: if/while exigem boolean ──────────────────────────

    def test_if_com_expressao_int_erro(self):
        """program t; var x : int; begin if 1 + 2 then x := 0 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.KW_IF, "if", 4, 1),
            Token(TokenType.INTEGER, "1", 4, 4),
            Token(TokenType.OP_ADD, "+", 4, 6),
            Token(TokenType.INTEGER, "2", 4, 8),
            Token(TokenType.KW_THEN, "then", 4, 10),
            Token(TokenType.IDENTIFIER, "x", 5, 1),
            Token(TokenType.OP_ASSIGN, ":=", 5, 3),
            Token(TokenType.INTEGER, "0", 5, 6),
        ])
        assert any("'if' deve ser 'boolean'" in e for e in erros)

    def test_if_com_expressao_relacional_ok(self):
        """program t; var x : int; begin if x = 1 then x := 0 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.KW_IF, "if", 4, 1),
            Token(TokenType.IDENTIFIER, "x", 4, 4),
            Token(TokenType.OP_EQ, "=", 4, 6),
            Token(TokenType.INTEGER, "1", 4, 8),
            Token(TokenType.KW_THEN, "then", 4, 10),
            Token(TokenType.IDENTIFIER, "x", 5, 1),
            Token(TokenType.OP_ASSIGN, ":=", 5, 3),
            Token(TokenType.INTEGER, "0", 5, 6),
        ])
        assert erros == ["Análise sintática concluída com sucesso!"]

    def test_while_com_expressao_int_erro(self):
        """program t; var x : int; begin while 1 do x := 0 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.KW_WHILE, "while", 4, 1),
            Token(TokenType.INTEGER, "1", 4, 7),
            Token(TokenType.KW_DO, "do", 4, 9),
            Token(TokenType.IDENTIFIER, "x", 5, 1),
            Token(TokenType.OP_ASSIGN, ":=", 5, 3),
            Token(TokenType.INTEGER, "0", 5, 6),
        ])
        assert any("'while' deve ser 'boolean'" in e for e in erros)

    # ── Fase 2E: Checagem de parâmetros ───────────────────────────

    def test_chamada_procedimento_numero_parametros_errado(self):
        """procedure soma(a : int; b : int); ... ; begin soma(1) end."""
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            # procedure soma(a : int; b : int); begin end;
            Token(TokenType.KW_PROCEDURE, "procedure", 2, 1),
            Token(TokenType.IDENTIFIER, "soma", 2, 11),
            Token(TokenType.LEFT_PAREN, "(", 2, 15),
            Token(TokenType.IDENTIFIER, "a", 2, 16),
            Token(TokenType.COLON, ":", 2, 18),
            Token(TokenType.KW_INT, "int", 2, 20),
            Token(TokenType.SEMICOLON, ";", 2, 23),
            Token(TokenType.IDENTIFIER, "b", 2, 25),
            Token(TokenType.COLON, ":", 2, 27),
            Token(TokenType.KW_INT, "int", 2, 29),
            Token(TokenType.RIGHT_PAREN, ")", 2, 32),
            Token(TokenType.SEMICOLON, ";", 2, 33),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
            Token(TokenType.KW_END, "end", 3, 7),
            Token(TokenType.SEMICOLON, ";", 3, 10),
            # begin soma(1) end.
            Token(TokenType.KW_BEGIN, "begin", 4, 1),
            Token(TokenType.IDENTIFIER, "soma", 5, 1),
            Token(TokenType.LEFT_PAREN, "(", 5, 5),
            Token(TokenType.INTEGER, "1", 5, 6),
            Token(TokenType.RIGHT_PAREN, ")", 5, 7),
            Token(TokenType.KW_END, "end", 6, 1),
            Token(TokenType.DOT, ".", 6, 4),
        ]
        erros = self._parse_tokens(tokens)
        assert any("espera 2 parâmetro(s), mas recebeu 1" in e for e in erros)

    def test_chamada_procedimento_tipo_parametro_errado(self):
        """procedure f(a : int); ... ; begin f(true) end."""
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_PROCEDURE, "procedure", 2, 1),
            Token(TokenType.IDENTIFIER, "f", 2, 11),
            Token(TokenType.LEFT_PAREN, "(", 2, 12),
            Token(TokenType.IDENTIFIER, "a", 2, 13),
            Token(TokenType.COLON, ":", 2, 15),
            Token(TokenType.KW_INT, "int", 2, 17),
            Token(TokenType.RIGHT_PAREN, ")", 2, 20),
            Token(TokenType.SEMICOLON, ";", 2, 21),
            Token(TokenType.KW_BEGIN, "begin", 3, 1),
            Token(TokenType.KW_END, "end", 3, 7),
            Token(TokenType.SEMICOLON, ";", 3, 10),
            Token(TokenType.KW_BEGIN, "begin", 4, 1),
            Token(TokenType.IDENTIFIER, "f", 5, 1),
            Token(TokenType.LEFT_PAREN, "(", 5, 2),
            Token(TokenType.KW_TRUE, "true", 5, 3),
            Token(TokenType.RIGHT_PAREN, ")", 5, 7),
            Token(TokenType.KW_END, "end", 6, 1),
            Token(TokenType.DOT, ".", 6, 4),
        ]
        erros = self._parse_tokens(tokens)
        assert any("esperado 'int', recebido 'boolean'" in e for e in erros)

    # ── Fase 2F: read/write com tipos mistos ──────────────────────

    def test_read_tipos_diferentes_erro(self):
        """program t; var a:int; b:boolean; begin read(a, b) end."""
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "a", 2, 5),
            Token(TokenType.COLON, ":", 2, 6),
            Token(TokenType.KW_INT, "int", 2, 8),
            Token(TokenType.SEMICOLON, ";", 2, 11),
            Token(TokenType.IDENTIFIER, "b", 3, 1),
            Token(TokenType.COLON, ":", 3, 2),
            Token(TokenType.KW_BOOLEAN, "boolean", 3, 4),
            Token(TokenType.SEMICOLON, ";", 3, 11),
            Token(TokenType.KW_BEGIN, "begin", 4, 1),
            Token(TokenType.KW_READ, "read", 5, 1),
            Token(TokenType.LEFT_PAREN, "(", 5, 5),
            Token(TokenType.IDENTIFIER, "a", 5, 6),
            Token(TokenType.COMMA, ",", 5, 7),
            Token(TokenType.IDENTIFIER, "b", 5, 9),
            Token(TokenType.RIGHT_PAREN, ")", 5, 10),
            Token(TokenType.KW_END, "end", 6, 1),
            Token(TokenType.DOT, ".", 6, 4),
        ]
        erros = self._parse_tokens(tokens)
        assert any("Tipos diferentes no 'read'" in e for e in erros)

    def test_write_tipos_diferentes_erro(self):
        """program t; var a:int; b:boolean; begin write(a, b) end."""
        from compiler.core.token import Token
        tokens = [
            Token(TokenType.KW_PROGRAM, "program", 1, 1),
            Token(TokenType.IDENTIFIER, "t", 1, 9),
            Token(TokenType.SEMICOLON, ";", 1, 10),
            Token(TokenType.KW_VAR, "var", 2, 1),
            Token(TokenType.IDENTIFIER, "a", 2, 5),
            Token(TokenType.COLON, ":", 2, 6),
            Token(TokenType.KW_INT, "int", 2, 8),
            Token(TokenType.SEMICOLON, ";", 2, 11),
            Token(TokenType.IDENTIFIER, "b", 3, 1),
            Token(TokenType.COLON, ":", 3, 2),
            Token(TokenType.KW_BOOLEAN, "boolean", 3, 4),
            Token(TokenType.SEMICOLON, ";", 3, 11),
            Token(TokenType.KW_BEGIN, "begin", 4, 1),
            Token(TokenType.KW_WRITE, "write", 5, 1),
            Token(TokenType.LEFT_PAREN, "(", 5, 6),
            Token(TokenType.IDENTIFIER, "a", 5, 7),
            Token(TokenType.COMMA, ",", 5, 8),
            Token(TokenType.IDENTIFIER, "b", 5, 10),
            Token(TokenType.RIGHT_PAREN, ")", 5, 11),
            Token(TokenType.KW_END, "end", 6, 1),
            Token(TokenType.DOT, ".", 6, 4),
        ]
        erros = self._parse_tokens(tokens)
        assert any("Tipos diferentes no 'write'" in e for e in erros)

    # ── Fase 2G: Operador div com operandos não inteiros ──────────

    def test_div_com_boolean_erro(self):
        """program t; var x:int; begin x := true / 1 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.KW_TRUE, "true", 4, 6),
            Token(TokenType.OP_DIV, "/", 4, 11),
            Token(TokenType.INTEGER, "1", 4, 13),
        ])
        assert any("div" in e and "numéricos" in e for e in erros)

    # ── Operadores aritméticos com tipos errados ──────────────────

    def test_soma_boolean_com_int_erro(self):
        """program t; var x:int; begin x := 1 + true end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_INT, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.INTEGER, "1", 4, 6),
            Token(TokenType.OP_ADD, "+", 4, 8),
            Token(TokenType.KW_TRUE, "true", 4, 10),
        ])
        assert any("numéricos" in e for e in erros)

    def test_and_com_int_erro(self):
        """program t; var x:boolean; begin x := 1 and 2 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_BOOLEAN, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.INTEGER, "1", 4, 6),
            Token(TokenType.KW_AND, "and", 4, 8),
            Token(TokenType.INTEGER, "2", 4, 12),
        ])
        assert any("'and' exige operandos 'boolean'" in e for e in erros)

    def test_not_com_int_erro(self):
        """program t; var x:boolean; begin x := not 1 end."""
        from compiler.core.token import Token
        erros = self._programa_com_var_e_cmd(TokenType.KW_BOOLEAN, [
            Token(TokenType.IDENTIFIER, "x", 4, 1),
            Token(TokenType.OP_ASSIGN, ":=", 4, 3),
            Token(TokenType.KW_NOT, "not", 4, 6),
            Token(TokenType.INTEGER, "1", 4, 10),
        ])
        assert any("'not' exige operando 'boolean'" in e for e in erros)

