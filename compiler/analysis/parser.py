from compiler.core.errors import ParserError
from compiler.core.token import Token
from compiler.core.token_type import TokenType
from compiler.tables.semantic_symbol_table import SemanticSymbolTable
from .grammar import GRAMMAR

EPSILON = "ε"  # Símbolo especial para representar a produção vazia

class Parser:
    """Analisador sintático de descida recursiva para a linguagem LALG."""

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0
        self.errors: list[str] = []
        self.first = {}
        self.follow = {}
        self.semantic_table = SemanticSymbolTable()
    
    # ── Propriedades e métodos auxiliares ──────────────────────────

    @property
    def _current_token(self) -> Token:
        """Retorna o token atual."""
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return self.tokens[-1]  # EOF

    def _advance(self) -> Token:
        """Avança para o próximo token e retorna o token anterior."""
        token = self._current_token
        if self.position < len(self.tokens) - 1:
            self.position += 1
        return token

    def _match(self, *token_types: TokenType) -> bool:
        """Verifica se o token atual é de um dos tipos esperados (sem consumir)."""
        return self._current_token.type in token_types

    def _expect(self, token_type: TokenType) -> Token:
        """Consome o token atual se for do tipo esperado, senão registra erro."""
        if self._current_token.type == token_type:
            return self._advance()
        else:
            token = self._current_token
            self._error(f"Esperado '{token_type.value}', encontrado '{token.value}'")
            return token

    def _error(self, message: str):
        """Registra um erro sintático com linha e coluna."""
        token = self._current_token
        error_msg = f"Erro na linha {token.line}, coluna {token.column}: {message}"
        self.errors.append(error_msg)

    def _semantic_error(self, message: str, line: int, column: int):
        """Registra um erro semântico com linha e coluna."""
        error_msg = f"Erro semântico na linha {line}, coluna {column}: {message}"
        self.errors.append(error_msg)

    def _sync(self, *sync_types: TokenType):
        """Modo pânico: avança até encontrar um token de sincronização."""
        while not self._match(TokenType.EOF, *sync_types):
            self._advance()

    # ── Ponto de entrada ──────────────────────────────────────────

    def parse(self) -> list[str]:
        """Executa a análise sintática e retorna lista de erros (vazia = sucesso)."""
        self._program()
        if not self.errors:
            self.errors.append("Análise sintática concluída com sucesso!")
        return self.errors

    # ── Regras gramaticais ────────────────────────────────────────

    def _program(self):
        """programa → 'program' identificador ';' bloco '.'"""
        self._expect(TokenType.KW_PROGRAM)
        token_id = self._expect(TokenType.IDENTIFIER)
        # Inserir nome do programa na tabela de símbolos (nível 0)
        self.semantic_table.inserir(
            cadeia=token_id.value,
            token=token_id.type,
            categoria="programa",
            tipo=None,
            linha=token_id.line,
            coluna=token_id.column,
        )
        self._expect(TokenType.SEMICOLON)
        self._block()
        self._expect(TokenType.DOT)

        # Verificar variáveis declaradas mas nunca utilizadas (warnings)
        nao_utilizadas = self.semantic_table.obter_nao_utilizadas()
        for sym in nao_utilizadas:
            self._semantic_error(
                f"'{sym.cadeia}' declarado mas nunca utilizado",
                sym.linha, sym.coluna,
            )

    def _block(self):
        """bloco → [declaração_de_variáveis] {declaração_de_procedimentos} comando_composto"""
        # Declaração de variáveis (opcional)
        if self._match(TokenType.KW_VAR):
            self._variable_declaration_part()

        # Declarações de procedimentos (zero ou mais)
        while self._match(TokenType.KW_PROCEDURE):
            self._procedure_declaration()

        # Comando composto obrigatório
        self._compound_statement()

    # ── Declarações ───────────────────────────────────────────────

    def _variable_declaration_part(self):
        """parte_de_declaração_de_variáveis → 'var' declaração_de_variáveis ';' {declaração_de_variáveis ';'}"""
        self._expect(TokenType.KW_VAR)
        self._variable_declaration()
        self._expect(TokenType.SEMICOLON)

        # Pode ter mais declarações (começa com identificador que é um tipo ou nome de variável)
        while self._match(TokenType.IDENTIFIER, TokenType.KW_INT, TokenType.KW_BOOLEAN):
            self._variable_declaration()
            self._expect(TokenType.SEMICOLON)

    def _variable_declaration(self):
        """declaração_de_variáveis → lista_de_identificadores ':' tipo"""
        id_tokens = self._identifier_list()
        self._expect(TokenType.COLON)
        tipo = self._type()

        # Inserir cada identificador na tabela com categoria 'var'
        for tk in id_tokens:
            existente = self.semantic_table.buscar_no_escopo(tk.value)
            if existente is not None:
                self._semantic_error(
                    f"'{tk.value}' já declarado neste escopo (linha {existente.linha})",
                    tk.line, tk.column,
                )
            else:
                self.semantic_table.inserir(
                    cadeia=tk.value,
                    token=tk.type,
                    categoria="var",
                    tipo=tipo,
                    linha=tk.line,
                    coluna=tk.column,
                )

    def _identifier_list(self) -> list[Token]:
        """lista_de_identificadores → identificador {',' identificador}

        Retorna a lista de tokens de identificadores coletados.
        """
        collected: list[Token] = []
        tk = self._expect(TokenType.IDENTIFIER)
        collected.append(tk)
        while self._match(TokenType.COMMA):
            self._advance()  # consome ','
            tk = self._expect(TokenType.IDENTIFIER)
            collected.append(tk)
        return collected

    def _type(self) -> str:
        """tipo → 'int' | 'real' | 'boolean'

        Retorna o tipo reconhecido como string ('int', 'real' ou 'boolean').
        """
        if self._match(TokenType.KW_INT):
            self._advance()
            return "int"
        elif self._match(TokenType.KW_REAL):
            self._advance()
            return "real"
        elif self._match(TokenType.KW_BOOLEAN):
            self._advance()
            return "boolean"
        else:
            self._error(f"Esperado tipo ('int', 'real' ou 'boolean'), encontrado '{self._current_token.value}'")
            return "int"  # fallback para continuar análise

    def _procedure_declaration(self):
        """declaração_de_procedimento → 'procedure' identificador [parâmetros_formais] ';' bloco ';'"""
        self._expect(TokenType.KW_PROCEDURE)
        token_id = self._expect(TokenType.IDENTIFIER)

        # Verificar duplicata e inserir procedimento na tabela
        existente = self.semantic_table.buscar_no_escopo(token_id.value)
        if existente is not None:
            self._semantic_error(
                f"'{token_id.value}' já declarado neste escopo (linha {existente.linha})",
                token_id.line, token_id.column,
            )
        else:
            self.semantic_table.inserir(
                cadeia=token_id.value,
                token=token_id.type,
                categoria="procedimento",
                tipo=None,
                linha=token_id.line,
                coluna=token_id.column,
            )

        # Entrar no escopo do procedimento (nível += 1)
        self.semantic_table.entrar_escopo()

        # Parâmetros formais (opcional) — já dentro do novo escopo
        if self._match(TokenType.LEFT_PAREN):
            self._formal_parameters()

        self._expect(TokenType.SEMICOLON)
        self._block()
        self._expect(TokenType.SEMICOLON)

        # Sair do escopo (remove variáveis locais, mantém parâmetros)
        self.semantic_table.sair_escopo()

    def _formal_parameters(self):
        """parâmetros_formais → '(' seção_de_parâmetros {';' seção_de_parâmetros} ')'"""
        self._expect(TokenType.LEFT_PAREN)
        self._parameter_section()

        while self._match(TokenType.SEMICOLON):
            self._advance()  # consome ';'
            self._parameter_section()

        self._expect(TokenType.RIGHT_PAREN)

    def _parameter_section(self):
        """seção_de_parâmetros → ['var'] lista_de_identificadores ':' tipo"""
        if self._match(TokenType.KW_VAR):
            self._advance()  # consome o 'var' opcional
            
        id_tokens = self._identifier_list()
        self._expect(TokenType.COLON)
        tipo = self._type()

        # Inserir cada identificador como parâmetro no escopo atual
        for tk in id_tokens:
            existente = self.semantic_table.buscar_no_escopo(tk.value)
            if existente is not None:
                self._semantic_error(
                    f"Parâmetro '{tk.value}' já declarado neste escopo (linha {existente.linha})",
                    tk.line, tk.column,
                )
            else:
                self.semantic_table.inserir(
                    cadeia=tk.value,
                    token=tk.type,
                    categoria="parametro",
                    tipo=tipo,
                    linha=tk.line,
                    coluna=tk.column,
                )

    # ── Comandos ──────────────────────────────────────────────────

    def _compound_statement(self):
        """comando_composto → 'begin' comando {';' comando} 'end'"""
        self._expect(TokenType.KW_BEGIN)

        self._statement()

        while self._match(TokenType.SEMICOLON):
            self._advance()  # consome ';'
            # Evita erro se vier 'end' logo após ';'
            if self._match(TokenType.KW_END):
                break
            self._statement()

        self._expect(TokenType.KW_END)

    def _statement(self):
        """comando → atribuição | chamada_procedimento | comando_composto | 
                     comando_if | comando_while | comando_for | 
                     comando_read | comando_write | (vazio)"""
        token = self._current_token

        if token.type == TokenType.IDENTIFIER:
            # Verificação semântica: identificador deve estar declarado
            sym = self.semantic_table.buscar(token.value)
            if sym is None:
                self._semantic_error(
                    f"'{token.value}' não declarado",
                    token.line, token.column,
                )
            else:
                self.semantic_table.marcar_utilizada(token.value)

            # Pode ser atribuição (id := expr) ou chamada de procedimento (id(args))
            self._advance()  # consome o identificador
            if self._match(TokenType.OP_ASSIGN):
                tipo_esq = sym.tipo if sym is not None else "erro"
                self._assignment_rest(tipo_esq, token)
            elif self._match(TokenType.LEFT_PAREN):
                self._procedure_call_rest(token)
            # Se não for nem := nem (, é chamada de procedimento sem parâmetros (válido)

        elif token.type == TokenType.KW_BEGIN:
            self._compound_statement()

        elif token.type == TokenType.KW_IF:
            self._if_statement()

        elif token.type == TokenType.KW_WHILE:
            self._while_statement()

        elif token.type == TokenType.KW_READ:
            self._read_statement()

        elif token.type == TokenType.KW_WRITE:
            self._write_statement()

        # else: comando vazio (permitido pela gramática)

    def _assignment_rest(self, tipo_esq: str, token_id: Token):
        """resto_da_atribuição → ':=' expressão (identificador já consumido)

        Verifica compatibilidade entre o tipo do lado esquerdo (variável)
        e o tipo do lado direito (expressão).
        """
        self._expect(TokenType.OP_ASSIGN)
        tipo_dir = self._expression()

        # Checagem de compatibilidade de tipos na atribuição
        if tipo_esq != "erro" and tipo_dir != "erro":
            if tipo_esq == "int" and tipo_dir != "int":
                self._semantic_error(
                    f"Tipos incompatíveis na atribuição: '{token_id.value}' é '{tipo_esq}', mas recebe '{tipo_dir}'",
                    token_id.line, token_id.column,
                )
            elif tipo_esq == "real" and tipo_dir not in ("int", "real"):
                self._semantic_error(
                    f"Tipos incompatíveis na atribuição: '{token_id.value}' é '{tipo_esq}', mas recebe '{tipo_dir}'",
                    token_id.line, token_id.column,
                )
            elif tipo_esq == "boolean" and tipo_dir != "boolean":
                self._semantic_error(
                    f"Tipos incompatíveis na atribuição: '{token_id.value}' é '{tipo_esq}', mas recebe '{tipo_dir}'",
                    token_id.line, token_id.column,
                )

    def _procedure_call_rest(self, token_proc: Token):
        """resto_da_chamada → '(' lista_expressões ')' (identificador já consumido)

        Verifica compatibilidade de parâmetros formais vs. reais:
        número, ordem e tipo.
        """
        self._expect(TokenType.LEFT_PAREN)
        tipos_reais = self._expression_list()
        self._expect(TokenType.RIGHT_PAREN)

        # Checagem de parâmetros formais vs. reais
        params_formais = self.semantic_table.obter_parametros(token_proc.value)
        if len(params_formais) != len(tipos_reais):
            self._semantic_error(
                f"Procedimento '{token_proc.value}' espera {len(params_formais)} "
                f"parâmetro(s), mas recebeu {len(tipos_reais)}",
                token_proc.line, token_proc.column,
            )
        else:
            for i, (formal, tipo_real) in enumerate(zip(params_formais, tipos_reais)):
                if formal.tipo != tipo_real and tipo_real != "erro":
                    self._semantic_error(
                        f"Parâmetro {i+1} de '{token_proc.value}': esperado "
                        f"'{formal.tipo}', recebido '{tipo_real}'",
                        token_proc.line, token_proc.column,
                    )

    def _expression_list(self) -> list[str]:
        """lista_de_expressões → expressão {',' expressão}

        Retorna a lista de tipos de cada expressão avaliada.
        """
        tipos: list[str] = []
        tipos.append(self._expression())
        while self._match(TokenType.COMMA):
            self._advance()  # consome ','
            tipos.append(self._expression())
        return tipos

    def _if_statement(self):
        """comando_if → 'if' expressão 'then' comando ['else' comando]"""
        token_if = self._expect(TokenType.KW_IF)
        tipo_expr = self._expression()

        # Expressão do if deve ser booleana
        if tipo_expr != "boolean" and tipo_expr != "erro":
            self._semantic_error(
                f"Expressão do 'if' deve ser 'boolean', encontrado '{tipo_expr}'",
                token_if.line, token_if.column,
            )

        self._expect(TokenType.KW_THEN)
        self._statement()

        if self._match(TokenType.KW_ELSE):
            self._advance()  # consome 'else'
            self._statement()

    def _while_statement(self):
        """comando_while → 'while' expressão 'do' comando"""
        token_while = self._expect(TokenType.KW_WHILE)
        tipo_expr = self._expression()

        # Expressão do while deve ser booleana
        if tipo_expr != "boolean" and tipo_expr != "erro":
            self._semantic_error(
                f"Expressão do 'while' deve ser 'boolean', encontrado '{tipo_expr}'",
                token_while.line, token_while.column,
            )

        self._expect(TokenType.KW_DO)
        self._statement()

    def _for_statement(self):
        """comando_for → 'for' identificador ':=' expressão 'to' expressão 'do' comando"""
        self._expect(TokenType.KW_FOR)
        token_id = self._expect(TokenType.IDENTIFIER)

        # Verificação semântica: variável de controle deve estar declarada
        sym = self.semantic_table.buscar(token_id.value)
        if sym is None:
            self._semantic_error(
                f"'{token_id.value}' não declarado",
                token_id.line, token_id.column,
            )
        else:
            self.semantic_table.marcar_utilizada(token_id.value)

        self._expect(TokenType.OP_ASSIGN)
        self._expression()
        self._expect(TokenType.KW_TO)
        self._expression()
        self._expect(TokenType.KW_DO)
        self._statement()

    def _read_statement(self):
        """comando_read → 'read' '(' lista_de_identificadores ')'"""
        token_read = self._expect(TokenType.KW_READ)
        self._expect(TokenType.LEFT_PAREN)
        id_tokens = self._identifier_list()

        # Verificação semântica: cada identificador no read deve estar declarado
        tipos: list[str] = []
        for tk in id_tokens:
            sym = self.semantic_table.buscar(tk.value)
            if sym is None:
                self._semantic_error(
                    f"'{tk.value}' não declarado",
                    tk.line, tk.column,
                )
            else:
                self.semantic_table.marcar_utilizada(tk.value)
                tipos.append(sym.tipo)

        # Checagem de homogeneidade de tipos no read
        if len(tipos) > 1:
            tipo_base = tipos[0]
            for i, t in enumerate(tipos[1:], start=1):
                if t != tipo_base:
                    self._semantic_error(
                        f"Tipos diferentes no 'read': '{id_tokens[0].value}' é "
                        f"'{tipo_base}', mas '{id_tokens[i].value}' é '{t}'",
                        token_read.line, token_read.column,
                    )
                    break

        self._expect(TokenType.RIGHT_PAREN)

    def _write_statement(self):
        """comando_write → 'write' '(' lista_de_expressões ')'"""
        token_write = self._expect(TokenType.KW_WRITE)
        self._expect(TokenType.LEFT_PAREN)
        tipos = self._expression_list()
        self._expect(TokenType.RIGHT_PAREN)

        # Checagem de homogeneidade de tipos no write
        tipos_validos = [t for t in tipos if t != "erro"]
        if len(tipos_validos) > 1:
            tipo_base = tipos_validos[0]
            for t in tipos_validos[1:]:
                if t != tipo_base:
                    self._semantic_error(
                        f"Tipos diferentes no 'write': mistura de '{tipo_base}' e '{t}'",
                        token_write.line, token_write.column,
                    )
                    break

    # ── Expressões ────────────────────────────────────────────────

    def _expression(self) -> str:
        """expressão → expressão_simples [operador_relacional expressão_simples]

        Retorna o tipo sintetizado da expressão.
        Se houver operador relacional, o tipo resultante é 'boolean'.
        """
        tipo_esq = self._simple_expression()

        if self._match(TokenType.OP_EQ, TokenType.OP_NEQ, TokenType.OP_LT,
                       TokenType.OP_GT, TokenType.OP_LE, TokenType.OP_GE):
            op_token = self._advance()  # consome o operador relacional
            tipo_dir = self._simple_expression()

            # Operadores relacionais exigem operandos numéricos comparáveis, ou boolean = boolean
            if tipo_esq != "erro" and tipo_dir != "erro":
                numericos = {"int", "real"}
                if (tipo_esq in numericos and tipo_dir in numericos):
                    pass # Válido: compara int vs int, int vs real, real vs real
                elif tipo_esq != tipo_dir:
                    self._semantic_error(
                        f"Tipos incompatíveis na comparação: '{tipo_esq}' {op_token.value} '{tipo_dir}'",
                        op_token.line, op_token.column,
                    )
            return "boolean"  # resultado de comparação é sempre boolean

        return tipo_esq

    def _simple_expression(self) -> str:
        """expressão_simples → ['+' | '-'] termo {('+' | '-' | 'or') termo}

        Retorna o tipo sintetizado.
        '+'/'-' exigem int; 'or' exige boolean.
        """
        # Sinal unário opcional no início
        sinal_unario = None
        if self._match(TokenType.OP_ADD, TokenType.OP_SUB):
            sinal_unario = self._advance()

        tipo_resultado = self._term()

        # Checagem do sinal unário: exige int ou real
        if sinal_unario is not None and tipo_resultado != "erro" and tipo_resultado not in ("int", "real"):
            self._semantic_error(
                f"Operador unário '{sinal_unario.value}' exige operando numérico ('int' ou 'real'), "
                f"encontrado '{tipo_resultado}'",
                sinal_unario.line, sinal_unario.column,
            )
            tipo_resultado = "erro"

        while self._match(TokenType.OP_ADD, TokenType.OP_SUB, TokenType.KW_OR):
            op_token = self._advance()  # consome o operador
            tipo_dir = self._term()

            if tipo_resultado != "erro" and tipo_dir != "erro":
                if op_token.type in (TokenType.OP_ADD, TokenType.OP_SUB):
                    # + e - exigem int ou real, e promovem para real se misturados
                    if tipo_resultado not in ("int", "real") or tipo_dir not in ("int", "real"):
                        self._semantic_error(
                            f"Operador '{op_token.value}' exige operandos numéricos ('int' ou 'real'), "
                            f"encontrado '{tipo_resultado}' e '{tipo_dir}'",
                            op_token.line, op_token.column,
                        )
                        tipo_resultado = "erro"
                    else:
                        tipo_resultado = "real" if "real" in (tipo_resultado, tipo_dir) else "int"
                elif op_token.type == TokenType.KW_OR:
                    # or exige boolean × boolean → boolean
                    if tipo_resultado != "boolean" or tipo_dir != "boolean":
                        self._semantic_error(
                            f"Operador 'or' exige operandos 'boolean', "
                            f"encontrado '{tipo_resultado}' e '{tipo_dir}'",
                            op_token.line, op_token.column,
                        )
                        tipo_resultado = "erro"
                    else:
                        tipo_resultado = "boolean"

        return tipo_resultado

    def _term(self) -> str:
        """termo → fator {('*' | '/' | 'and') fator}

        Retorna o tipo sintetizado.
        '*' e '/' (div) exigem int; 'and' exige boolean.
        """
        tipo_resultado = self._factor()

        while self._match(TokenType.OP_MUL, TokenType.OP_DIV, TokenType.KW_AND):
            op_token = self._advance()  # consome o operador
            tipo_dir = self._factor()

            if tipo_resultado != "erro" and tipo_dir != "erro":
                if op_token.type in (TokenType.OP_MUL, TokenType.OP_DIV):
                    # * e / (div) exigem int ou real e promovem
                    if tipo_resultado not in ("int", "real") or tipo_dir not in ("int", "real"):
                        msg_op = "div" if op_token.type == TokenType.OP_DIV else op_token.value
                        self._semantic_error(
                            f"Operador '{msg_op}' exige operandos numéricos ('int' ou 'real'), "
                            f"encontrado '{tipo_resultado}' e '{tipo_dir}'",
                            op_token.line, op_token.column,
                        )
                        tipo_resultado = "erro"
                    else:
                        tipo_resultado = "real" if "real" in (tipo_resultado, tipo_dir) else "int"
                elif op_token.type == TokenType.KW_AND:
                    # and exige boolean × boolean → boolean
                    if tipo_resultado != "boolean" or tipo_dir != "boolean":
                        self._semantic_error(
                            f"Operador 'and' exige operandos 'boolean', "
                            f"encontrado '{tipo_resultado}' e '{tipo_dir}'",
                            op_token.line, op_token.column,
                        )
                        tipo_resultado = "erro"
                    else:
                        tipo_resultado = "boolean"

        return tipo_resultado

    def _factor(self) -> str:
        """fator → identificador [chamada] | número | '(' expressão ')' | 'not' fator | 'true' | 'false'

        Retorna o tipo sintetizado do fator.
        """
        token = self._current_token

        if token.type == TokenType.IDENTIFIER:
            # Verificação semântica: identificador deve estar declarado
            sym = self.semantic_table.buscar(token.value)
            tipo_retorno = "erro"
            if sym is None:
                self._semantic_error(
                    f"'{token.value}' não declarado",
                    token.line, token.column,
                )
            else:
                self.semantic_table.marcar_utilizada(token.value)
                # Restrição de categoria: em fator, só pode ser var ou parametro
                if sym.categoria not in ("var", "parametro"):
                    self._semantic_error(
                        f"'{token.value}' não é variável nem parâmetro "
                        f"(categoria: '{sym.categoria}')",
                        token.line, token.column,
                    )
                else:
                    tipo_retorno = sym.tipo if sym.tipo is not None else "erro"

            self._advance()
            # Pode ser chamada de função: identificador '(' lista_expressões ')'
            if self._match(TokenType.LEFT_PAREN):
                self._expect(TokenType.LEFT_PAREN)
                self._expression_list()
                self._expect(TokenType.RIGHT_PAREN)

            return tipo_retorno

        elif token.type in (TokenType.INTEGER, TokenType.REAL):
            tipo = "int" if token.type == TokenType.INTEGER else "real"
            self._advance()
            return tipo

        elif token.type == TokenType.LEFT_PAREN:
            self._advance()  # consome '('
            tipo = self._expression()
            self._expect(TokenType.RIGHT_PAREN)
            return tipo

        elif token.type == TokenType.KW_NOT:
            not_token = self._advance()  # consome 'not'
            tipo_operando = self._factor()
            # not exige operando boolean
            if tipo_operando != "erro" and tipo_operando != "boolean":
                self._semantic_error(
                    f"Operador 'not' exige operando 'boolean', "
                    f"encontrado '{tipo_operando}'",
                    not_token.line, not_token.column,
                )
                return "erro"
            return "boolean"

        elif token.type in (TokenType.KW_TRUE, TokenType.KW_FALSE):
            self._advance()
            return "boolean"

        else:
            self._error(f"Fator esperado, encontrado '{token.value}'")
            self._advance()  # avança para evitar loop infinito

    # ── Funções Auxiliares Parser Top-Down ────────────────────────

    def _first(self, symbol) -> set[TokenType]:
        """Retorna o conjunto FIRST de um símbolo gramatical."""

        # Verifica se é um terminal, se for, o FIRST é ele mesmo
        if isinstance(symbol, TokenType):
            return {symbol}

        # Se o FIRST desse não-terminal já foi calculado, retorna o valor armazenado
        if symbol in self.first:
            return self.first[symbol]

        self.first[symbol] = set() # marca como visitado

        # Percorre todas as produções do símbolo não-terminal
        for production in GRAMMAR[symbol]:
            nullable = True # assume inicialmente que essa produção consegue gerar EPSILON
            # Percorre os símbolos da produção
            for production_symbol in production:
                first_symbol = self._first(production_symbol) # calcula o first do símbolo atual
                # Adiciona ao first do não-terminal todos os símbolos encontrados, exceto EPSILON
                self.first[symbol] |= (first_symbol - {EPSILON}) 
                # Se esse símbolo não produz EPSILON, a produção interrompe nele
                if EPSILON not in first_symbol:
                    nullable = False
                    break

            # Se todos os símbolos da produção geram EPSILON, a produção também gera EPSILON
            if nullable:
                self.first[symbol].add(EPSILON)

        return self.first[symbol]

    def _follow(self) -> dict[str, set[TokenType]]:
        """Calcula o conjunto FOLLOW de todos os não-terminais da gramática."""
        # Inicializa FOLLOW de todos os não-terminais
        self.follow = {nt: set() for nt in GRAMMAR}

        # # Regra 1: FOLLOW do símbolo inicial contém EOF ($)
        start_symbol = next(iter(GRAMMAR))
        self.follow[start_symbol].add(TokenType.EOF)

        # Itera até que não haja mais alterações nos conjuntos FOLLOW
        flag = True
        while flag:
            flag = False
            # Percorre todas as produções
            # lhs = Left Hand Side (não-terminal)
            # productions = lista de produções desse não-terminal
            for lhs, productions in GRAMMAR.items():
                for production in productions:
                    # Percorre todos os símbolos da produção
                    for i, symbol in enumerate(production):
                        # FOLLOW só existe para não-terminais
                        if isinstance(symbol, TokenType):
                            continue
                        # Regra 2: Se houver símbolos à direita do símbolo 
                        # atual, calcula o FIRST do restante da produção
                        beta = production[i + 1:]
                        if beta:
                            nullable = True # assume inicialmente que todos os símbolos à direita podem gerar ε
                            for b in beta:
                                first_b = self._first(b)
                                before = len(self.follow[symbol]) # tamanho do FOLLOW antes da atualização
                                self.follow[symbol] |= (first_b - {EPSILON}) # adiciona ao FOLLOW(A) todos os elementos de FIRST(B) exceto ε
                                # verifica se houve alteração no FOLLOW do símbolo
                                if len(self.follow[symbol]) != before: 
                                    flag = True
                                # verifica se o símbolo atual gera ε
                                if EPSILON not in first_b:
                                    nullable = False
                                    break
                            # Regra 3: Se A é o último símbolo ou todos os símbolos
                            # após A podem gerar ε,adiciona FOLLOW(LHS) ao FOLLOW(A)
                            if nullable:
                                before = len(self.follow[symbol])
                                self.follow[symbol] |= self.follow[lhs]
                                if len(self.follow[symbol]) != before:
                                    flag = True

                        # Se não houver símbolos à direita, adiciona o FOLLOW do lhs
                        else:
                            before = len(self.follow[symbol])
                            self.follow[symbol] |= self.follow[lhs]
                            if len(self.follow[symbol]) != before:
                                flag = True

        return self.follow

    def _head(self, production) -> TokenType:
        """Retorna o símbolo CABEÇA de uma produção."""
        return production[0] if production else "ε"

    def _last_symbol(self, production) -> list:
        """Retorna o(s) símbolo(s) ÚLTIMO de uma produção."""
        return {symbol[-1] if symbol else "ε" for symbol in GRAMMAR[production]}