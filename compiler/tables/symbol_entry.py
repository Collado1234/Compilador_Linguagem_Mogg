from dataclasses import dataclass, field
from compiler.core.token_type import TokenType


@dataclass
class SymbolEntry:
    """Representa uma entrada na tabela de símbolos semântica.

    Cada identificador declarado no programa-fonte gera uma entrada com
    os atributos necessários para as verificações semânticas.
    """

    cadeia: str                    # Lexema do identificador (ex: "x", "soma")
    token: TokenType               # Tipo do token léxico (IDENTIFIER)
    categoria: str                 # "var", "procedimento", "parametro", "programa"
    tipo: str | None               # "int", "boolean", None (procedimentos)
                                   # TODO: avaliar suporte a tipo 'real' no futuro
    escopo: int                    # Nível de aninhamento no momento da inserção
    linha: int                     # Linha da declaração (para mensagens de erro)
    coluna: int                    # Coluna da declaração
    utilizada: bool = False        # Flag: o identificador foi referenciado?
    valor: object = field(default=None)
    # NOTA: campo 'valor' reservado para futura geração de código.
    #       Por enquanto inicializado como None.
