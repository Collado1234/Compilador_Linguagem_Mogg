from compiler.core.token_type import TokenType


class MepaGenerator:
    """
    Gerador de código MEPA para a linguagem LALG.

    O gerador trabalha diretamente sobre os tokens produzidos pelo lexer,
    utilizando a tabela de símbolos semântica para resolver identificadores.
    """

    def __init__(self, tokens, semantic_table):
        self.tokens = tokens
        self.semantic_table = semantic_table

        self.position = 0
        self.code = []

        # Endereços das variáveis na memória MEPA.
        self.addresses = {}

        # Próximo endereço disponível.
        self.next_address = 0

        self.next_label = 0

    # ==========================================================
    # Auxiliares
    # ==========================================================

    @property
    def current(self):
        return self.tokens[self.position]

    def advance(self):
        token = self.current

        if self.position < len(self.tokens) - 1:
            self.position += 1

        return token

    def match(self, *types):
        return self.current.type in types

    def expect(self, token_type):
        if self.current.type != token_type:
            raise ValueError(
                f"Esperado {token_type.value}, "
                f"encontrado {self.current.value}"
            )

        return self.advance()

    def emit(self, instruction):
        self.code.append(instruction)


    def new_label(self):
        """Cria um novo identificador de label."""
        label = f"L{self.next_label}"
        self.next_label += 1
        return label


    def emit_label(self, label):
        self.code.append(f"LABEL {label}")  
    # ==========================================================
    # Geração principal
    # ==========================================================

    def generate(self):
        """
        Gera o programa MEPA completo.
        """

        self._build_addresses()

        self.emit("INPP")

        # Aloca todas as variáveis do programa principal.
        if self.next_address > 0:
            self.emit(f"AMEM {self.next_address}")

        self._find_begin()
        self._generate_commands()

        # Libera memória das variáveis.
        if self.next_address > 0:
            self.emit(f"DMEM {self.next_address}")

        self.emit("PARA")

        self._resolve_labels()

        return self.code

    # ==========================================================
    # Tabela de endereços
    # ==========================================================

    def _build_addresses(self):
        """
        Atribui endereços MEPA às variáveis do escopo principal.

        Não alteramos a tabela semântica.
        O mapeamento fica exclusivamente no gerador.
        """

        for symbol in self.semantic_table.symbols:

            if symbol.categoria in ("var", "parametro"):
                if symbol.escopo == 0:
                    self.addresses[symbol.cadeia] = self.next_address
                    self.next_address += 1

    # ==========================================================
    # Localização do bloco principal
    # ==========================================================

    def _find_begin(self):
        """
        Localiza o primeiro BEGIN do programa principal.

        Procedimentos são ignorados nesta primeira etapa.
        """

        while not self.match(TokenType.KW_BEGIN, TokenType.EOF):
            self.advance()

        self.expect(TokenType.KW_BEGIN)

    # ==========================================================
    # Comandos
    # ==========================================================

    def _generate_commands(self):
        """
        Gera comandos até o END do bloco principal.
        """

        while not self.match(TokenType.KW_END, TokenType.EOF):

            self._generate_command()

            if self.match(TokenType.SEMICOLON):
                self.advance()

    def _generate_command(self):

        if self.match(TokenType.IDENTIFIER):
            self._generate_identifier_command()

        elif self.match(TokenType.KW_WRITE):
            self._generate_write()

        elif self.match(TokenType.KW_READ):
            self._generate_read()

        elif self.match(TokenType.KW_IF):
            self._generate_if()

        elif self.match(TokenType.KW_WHILE):
            self._generate_while()

        elif self.match(TokenType.KW_BEGIN):
            self.advance()
            self._generate_commands()
            self.expect(TokenType.KW_END)

        else:
            # Comando que ainda não implementamos.
            self.advance()

    # ==========================================================
    # Atribuição
    # ==========================================================

    def _generate_identifier_command(self):

        identifier = self.advance()

        # Chamada de procedimento.
        if self.match(TokenType.LEFT_PAREN):
            self._skip_procedure_call()
            return

        # Atribuição.
        if self.match(TokenType.OP_ASSIGN):

            self.advance()

            self._generate_expression()

            address = self.addresses.get(identifier.value)

            if address is None:
                raise ValueError(
                    f"Variável '{identifier.value}' "
                    f"não possui endereço MEPA."
                )

            self.emit(f"ARMZ {address}")

    # ==========================================================
    # Write
    # ==========================================================

    def _generate_write(self):

        self.expect(TokenType.KW_WRITE)
        self.expect(TokenType.LEFT_PAREN)

        self._generate_expression()
        self.emit("IMPR")

        while self.match(TokenType.COMMA):
            self.advance()

            self._generate_expression()
            self.emit("IMPR")

        self.expect(TokenType.RIGHT_PAREN)

    # ==========================================================
    # Read
    # ==========================================================

    def _generate_read(self):

        self.expect(TokenType.KW_READ)
        self.expect(TokenType.LEFT_PAREN)

        while True:

            identifier = self.expect(TokenType.IDENTIFIER)

            address = self.addresses.get(identifier.value)

            if address is None:
                raise ValueError(
                    f"Variável '{identifier.value}' "
                    f"não possui endereço MEPA."
                )

            self.emit("LEIT")
            self.emit(f"ARMZ {address}")

            if not self.match(TokenType.COMMA):
                break

            self.advance()

        self.expect(TokenType.RIGHT_PAREN)

    # ==========================================================
    # Expressões
    # ==========================================================

    def _generate_expression(self):

        self._generate_simple_expression()

        if self.match(
            TokenType.OP_EQ,
            TokenType.OP_NEQ,
            TokenType.OP_LT,
            TokenType.OP_GT,
            TokenType.OP_LE,
            TokenType.OP_GE,
        ):

            operator = self.advance()

            self._generate_simple_expression()

            instructions = {
                TokenType.OP_EQ: "CMIG",
                TokenType.OP_NEQ: "CMDG",
                TokenType.OP_LT: "CMME",
                TokenType.OP_GT: "CMMA",
                TokenType.OP_LE: "CMEG",
                TokenType.OP_GE: "CMAG",
            }

            self.emit(instructions[operator.type])

    def _generate_simple_expression(self):

        if self.match(TokenType.OP_ADD):
            self.advance()
            self._generate_term()

        elif self.match(TokenType.OP_SUB):
            self.advance()
            self._generate_term()
            self.emit("INVR")

        else:
            self._generate_term()

        while self.match(
            TokenType.OP_ADD,
            TokenType.OP_SUB,
            TokenType.KW_OR,
        ):

            operator = self.advance()

            self._generate_term()

            instructions = {
                TokenType.OP_ADD: "SOMA",
                TokenType.OP_SUB: "SUBT",
                TokenType.KW_OR: "DISJ",
            }

            self.emit(instructions[operator.type])

    def _generate_term(self):

        self._generate_factor()

        while self.match(
            TokenType.OP_MUL,
            TokenType.OP_DIV,
            TokenType.KW_AND,
        ):

            operator = self.advance()

            self._generate_factor()

            instructions = {
                TokenType.OP_MUL: "MULT",
                TokenType.OP_DIV: "DIVI",
                TokenType.KW_AND: "CONJ",
            }

            self.emit(instructions[operator.type])

    def _generate_factor(self):

        token = self.current

        # Identificador
        if token.type == TokenType.IDENTIFIER:

            self.advance()

            address = self.addresses.get(token.value)

            if address is None:
                raise ValueError(
                    f"Variável '{token.value}' "
                    f"não possui endereço MEPA."
                )

            self.emit(f"CRVL {address}")

            return

        # Número inteiro
        if token.type == TokenType.INTEGER:

            self.advance()
            self.emit(f"CRCT {token.value}")

            return

        # Número real
        if token.type == TokenType.REAL:

            self.advance()
            self.emit(f"CRCT {token.value}")

            return

        # True
        if token.type == TokenType.KW_TRUE:

            self.advance()
            self.emit("CRCT 1")

            return

        # False
        if token.type == TokenType.KW_FALSE:

            self.advance()
            self.emit("CRCT 0")

            return

        # NOT
        if token.type == TokenType.KW_NOT:

            self.advance()

            self._generate_factor()

            self.emit("NEGA")

            return

        # Expressão entre parênteses
        if token.type == TokenType.LEFT_PAREN:

            self.advance()

            self._generate_expression()

            self.expect(TokenType.RIGHT_PAREN)

            return

        raise ValueError(
            f"Fator inesperado: {token.value}"
        )

    # ==========================================================
    # Construções ainda não implementadas
    # ==========================================================

    def _skip_procedure_call(self):

        self.expect(TokenType.LEFT_PAREN)

        depth = 1

        while depth > 0:

            token = self.advance()

            if token.type == TokenType.LEFT_PAREN:
                depth += 1

            elif token.type == TokenType.RIGHT_PAREN:
                depth -= 1

    def _generate_if(self):

        self.expect(TokenType.KW_IF)

        else_label = self.new_label()
        end_label = self.new_label()

        self._generate_expression()

        self.emit(f"DSVF {else_label}")

        self.expect(TokenType.KW_THEN)

        # THEN
        self._generate_command()

        # Se executou o THEN, pula o ELSE
        self.emit(f"DSVS {end_label}")

        # ELSE
        self.emit_label(else_label)

        if self.match(TokenType.KW_ELSE):
            self.advance()
            self._generate_command()

        # Fim
        self.emit_label(end_label)

    
    def _resolve_labels(self):
        """
        Converte labels simbólicos em endereços numéricos MEPA.
        """

        # Primeiro descobrimos o endereço de cada label.
        labels = {}

        instruction_index = 0

        for instruction in self.code:

            if instruction.startswith("LABEL "):
                label = instruction.split(" ", 1)[1]
                labels[label] = instruction_index

            else:
                instruction_index += 1

        # Depois substituímos os desvios.
        resolved = []

        for instruction in self.code:

            # Labels não são instruções MEPA.
            if instruction.startswith("LABEL "):
                continue

            parts = instruction.split()

            if len(parts) == 2 and parts[0] in ("DSVF", "DSVS"):
                label = parts[1]

                if label in labels:
                    instruction = f"{parts[0]} {labels[label]}"

            resolved.append(instruction)

        self.code = resolved

    def _generate_while(self):
        self.expect(TokenType.KW_WHILE)

        start_label = self.new_label()
        end_label = self.new_label()

        # Início do while
        self.emit_label(start_label)

        # Gera a condição
        self._generate_expression()

        # Se falso, sai do while
        self.emit(f"DSVF {end_label}")

        self.expect(TokenType.KW_DO)

        # Corpo do while
        self._generate_command()

        # Volta para testar a condição novamente
        self.emit(f"DSVS {start_label}")

        # Fim do while
        self.emit_label(end_label)