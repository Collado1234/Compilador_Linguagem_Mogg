class MepaInterpreter:
    """
    Interpretador de código MEPA.

    Executa as instruções geradas pelo MepaGenerator utilizando:
        D -> memória/pilha de dados
        s -> índice do topo da pilha
        i -> contador de instruções
    """

    def __init__(self, code):
        self.code = code

        # Memória/pilha de dados.
        self.data = []

        # Topo da pilha.
        # MEPA começa com s = -1.
        self.s = -1

        # Contador de instruções.
        self.i = 0

        # Saída produzida por IMPR/IMPC/IMPE.
        self.output = []

        # Entradas fornecidas para LEIT/LECH.
        self.input_values = []
        self.input_position = 0

    # Auxiliares da pilha
    def _push(self, value):
        """Empilha um valor."""
        self.s += 1

        # Garante espaço suficiente na memória.
        if self.s >= len(self.data):
            self.data.append(value)
        else:
            self.data[self.s] = value

    def _pop(self):
        """Desempilha e retorna o valor do topo."""
        if self.s < 0:
            raise RuntimeError("Erro MEPA: pilha vazia.")

        value = self.data[self.s]
        self.s -= 1

        return value

    def _top(self):
        """Retorna o valor do topo sem desempilhar."""
        if self.s < 0:
            raise RuntimeError("Erro MEPA: pilha vazia.")

        return self.data[self.s]

    def _binary_operation(self, operation):
        """
        Executa uma operação binária sobre os dois valores do topo.

        Exemplo:
            D[s-1] = D[s-1] + D[s]
            s = s - 1
        """

        if self.s < 1:
            raise RuntimeError(
                "Erro MEPA: operandos insuficientes na pilha."
            )

        right = self.data[self.s]
        left = self.data[self.s - 1]

        self.data[self.s - 1] = operation(left, right)
        self.s -= 1

    # Execução principal
    def run(self, input_values=None):
        """
        Executa o código MEPA completo.

        Parâmetros:
            input_values:
                Lista opcional de valores utilizados pelas instruções
                LEIT e LECH.

        Retorna:
            Lista contendo os valores produzidos pelas instruções de saída.
        """

        self.data = []
        self.s = -1
        self.i = 0
        self.output = []

        self.input_values = list(input_values or [])
        self.input_position = 0

        while self.i < len(self.code):

            instruction = self.code[self.i]

            # Separa instrução e argumento.
            parts = instruction.strip().split(maxsplit=1)

            operation = parts[0].upper()
            argument = parts[1] if len(parts) > 1 else None

            # Controle do programa
            if operation == "INPP":
                # s := -1
                self.s = -1
                self.data = []

                self.i += 1

            elif operation == "PARA":
                # Termina a execução.
                break

            elif operation == "NADA":
                # Comando nulo.
                self.i += 1

            # Memória
            elif operation == "AMEM":
                amount = self._parse_argument(argument)

                # s := s + m
                self.s += amount

                # Garante que a memória tenha espaço suficiente.
                while len(self.data) <= self.s:
                    self.data.append(0)

                self.i += 1

            elif operation == "DMEM":
                amount = self._parse_argument(argument)

                # s := s - m
                self.s -= amount

                self.i += 1

            # Constantes / variáveis
            elif operation == "CRCT":
                value = self._parse_value(argument)

                self._push(value)

                self.i += 1

            elif operation == "CRVL":
                address = self._parse_argument(argument)

                self._check_address(address)

                self._push(self.data[address])

                self.i += 1

            elif operation == "ARMZ":
                address = self._parse_argument(argument)

                self._check_address(address)

                value = self._pop()

                self.data[address] = value

                self.i += 1

            # Aritmética
            elif operation == "SOMA":
                self._binary_operation(lambda a, b: a + b)

                self.i += 1

            elif operation == "SUBT":
                self._binary_operation(lambda a, b: a - b)

                self.i += 1

            elif operation == "MULT":
                self._binary_operation(lambda a, b: a * b)

                self.i += 1

            elif operation == "DIVI":
                self._binary_operation(self._divide)

                self.i += 1

            elif operation == "MODI":
                self._binary_operation(self._mod)

                self.i += 1

            elif operation == "INVR":
                value = self._pop()

                self._push(-value)

                self.i += 1

            # Lógica
            elif operation == "CONJ":
                self._binary_operation(
                    lambda a, b: 1 if a == 1 and b == 1 else 0
                )

                self.i += 1

            elif operation == "DISJ":
                self._binary_operation(
                    lambda a, b: 1 if a == 1 or b == 1 else 0
                )

                self.i += 1

            elif operation == "NEGA":
                value = self._pop()

                self._push(1 - value)

                self.i += 1

            # Comparações
            elif operation == "CMME":
                self._binary_operation(
                    lambda a, b: 1 if a < b else 0
                )

                self.i += 1

            elif operation == "CMMA":
                self._binary_operation(
                    lambda a, b: 1 if a > b else 0
                )

                self.i += 1

            elif operation == "CMIG":
                self._binary_operation(
                    lambda a, b: 1 if a == b else 0
                )

                self.i += 1

            elif operation == "CMDG":
                self._binary_operation(
                    lambda a, b: 1 if a != b else 0
                )

                self.i += 1

            elif operation == "CMAG":
                self._binary_operation(
                    lambda a, b: 1 if a >= b else 0
                )

                self.i += 1

            elif operation == "CMEG":
                self._binary_operation(
                    lambda a, b: 1 if a <= b else 0
                )

                self.i += 1

            # Desvios
            elif operation == "DSVS":
                address = self._parse_argument(argument)

                self._check_instruction_address(address)

                self.i = address

            elif operation == "DSVF":
                address = self._parse_argument(argument)

                self._check_instruction_address(address)

                condition = self._pop()

                if condition == 0:
                    self.i = address
                else:
                    self.i += 1

            # Entrada
            elif operation == "LEIT":
                value = self._read_input()

                self._push(value)

                self.i += 1

            elif operation == "LECH":
                value = self._read_input()

                self._push(value)

                self.i += 1

            # Saída
            elif operation == "IMPR":
                value = self._pop()

                self.output.append(str(value))

                self.i += 1

            elif operation == "IMPC":
                value = self._pop()

                self.output.append(chr(int(value)))

                self.i += 1

            elif operation == "IMPE":
                self.output.append("\n")

                self.i += 1

            # Instrução desconhecida
            else:
                raise RuntimeError(
                    f"Erro MEPA: instrução desconhecida "
                    f"'{instruction}' na posição {self.i}."
                )

        return self.output

    # Conversão de argumentos
    @staticmethod
    def _parse_argument(argument):
        """Converte um argumento de instrução para inteiro."""

        if argument is None:
            raise RuntimeError(
                "Erro MEPA: instrução requer argumento."
            )

        try:
            return int(argument)
        except ValueError:
            raise RuntimeError(
                f"Erro MEPA: argumento inválido '{argument}'."
            )

    @staticmethod
    def _parse_value(argument):
        """
        Converte o argumento de CRCT para número.

        Aceita inteiros e reais.
        """

        if argument is None:
            raise RuntimeError(
                "Erro MEPA: CRCT requer uma constante."
            )

        try:
            if "." in argument:
                return float(argument)

            return int(argument)

        except ValueError:
            raise RuntimeError(
                f"Erro MEPA: constante inválida '{argument}'."
            )

    
    # Entrada

    def _read_input(self):

        if self.input_position >= len(self.input_values):
            raise RuntimeError(
                "Erro MEPA: instrução de entrada executada, "
                "mas não há valores de entrada disponíveis."
            )

        value = self.input_values[self.input_position]
        self.input_position += 1

        return value

    # Validações
    def _check_address(self, address):

        if address < 0 or address >= len(self.data):
            raise RuntimeError(
                f"Erro MEPA: endereço de memória inválido: {address}."
            )

    def _check_instruction_address(self, address):

        if address < 0 or address >= len(self.code):
            raise RuntimeError(
                f"Erro MEPA: endereço de instrução inválido: {address}."
            )

    # Operações especiais
    @staticmethod
    def _divide(a, b):

        if b == 0:
            raise RuntimeError(
                "Erro MEPA: divisão por zero."
            )

        return a / b

    @staticmethod
    def _mod(a, b):

        if b == 0:
            raise RuntimeError(
                "Erro MEPA: divisão por zero em MODI."
            )

        return a % b

    # Saída formatada
    def get_output(self):
        """
        Retorna a saída do programa como uma única string.
        """

        return "".join(self.output)