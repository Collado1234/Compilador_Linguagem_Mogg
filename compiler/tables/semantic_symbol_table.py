from compiler.core.token_type import TokenType
from compiler.tables.symbol_entry import SymbolEntry


class SemanticSymbolTable:
    """Tabela de símbolos dinâmica para análise semântica.

    Gerencia identificadores declarados pelo programador com controle
    de escopo (níveis de aninhamento). Independente da Symbol_Table
    usada pelo Scanner para palavras reservadas.

    A estrutura interna é uma lista que funciona como pilha de escopos:
    - Inserções sempre vão ao final.
    - Buscas percorrem de trás para frente (regra do aninhamento mais próximo).
    - Remoção em bloco ao sair de um escopo.
    """

    def __init__(self):
        self.symbols: list[SymbolEntry] = []
        self.nivel: int = 0  # Nível 0 = programa principal

    # ── Controle de escopo ────────────────────────────────────────

    def entrar_escopo(self) -> None:
        """Incrementa o nível de escopo ao entrar em um procedimento."""
        self.nivel += 1

    def sair_escopo(self) -> None:
        """Remove variáveis locais do escopo atual e decrementa o nível.

        ATENÇÃO CRÍTICA (SPECS.md §2): ao remover elementos locais de um
        procedimento, os parâmetros precisam ser MANTIDOS na tabela.
        """
        self._remover_escopo()

    def _remover_escopo(self) -> None:
        """Remove entradas do escopo atual, preservando parâmetros.

        Parâmetros (categoria == 'parametro') são mantidos porque podem
        ser referenciados em verificações posteriores (ex: checagem de
        chamadas de procedimento).
        """
        self.symbols = [
            s for s in self.symbols
            if not (s.escopo == self.nivel and s.categoria != "parametro")
        ]
        self.nivel -= 1

    # ── Inserção ──────────────────────────────────────────────────

    def inserir(
        self,
        cadeia: str,
        token: TokenType,
        categoria: str,
        tipo: str | None,
        linha: int,
        coluna: int,
    ) -> None:
        """Insere um novo símbolo na tabela no escopo atual.

        Args:
            cadeia:    Lexema do identificador.
            token:     Tipo do token léxico (geralmente IDENTIFIER).
            categoria: 'var', 'procedimento', 'parametro' ou 'programa'.
            tipo:      'int', 'boolean' ou None (para procedimentos/programa).
            linha:     Linha da declaração no código-fonte.
            coluna:    Coluna da declaração no código-fonte.
        """
        entry = SymbolEntry(
            cadeia=cadeia,
            token=token,
            categoria=categoria,
            tipo=tipo,
            escopo=self.nivel,
            linha=linha,
            coluna=coluna,
            utilizada=False,
            valor=None,
        )
        self.symbols.append(entry)

    # ── Busca ─────────────────────────────────────────────────────

    def buscar(self, cadeia: str) -> SymbolEntry | None:
        """Busca um símbolo pelo lexema, do escopo mais interno para o externo.

        Implementa a 'regra do aninhamento mais próximo': percorre a lista
        de trás para frente e retorna a primeira ocorrência encontrada
        (que será a do escopo mais interno).

        Returns:
            O SymbolEntry encontrado, ou None se não existir.
        """
        for symbol in reversed(self.symbols):
            if symbol.cadeia == cadeia:
                return symbol
        return None

    def buscar_no_escopo(self, cadeia: str) -> SymbolEntry | None:
        """Busca um símbolo restrito ao escopo (nível) atual.

        Usado para detectar declaração duplicada no mesmo escopo.

        Returns:
            O SymbolEntry se existir no escopo atual, ou None.
        """
        for symbol in reversed(self.symbols):
            if symbol.cadeia == cadeia and symbol.escopo == self.nivel:
                return symbol
        return None

    # ── Marcação de uso ───────────────────────────────────────────

    def marcar_utilizada(self, cadeia: str) -> None:
        """Marca o símbolo como utilizado (flag 'utilizada' = True).

        Busca usando a regra do aninhamento mais próximo.
        Se o símbolo não for encontrado, não faz nada (o erro de
        'não declarado' deve ser tratado separadamente pelo parser).
        """
        symbol = self.buscar(cadeia)
        if symbol is not None:
            symbol.utilizada = True

    def obter_nao_utilizadas(self) -> list[SymbolEntry]:
        """Retorna todos os símbolos que foram declarados mas nunca utilizados.

        Útil para emitir warnings ao final da compilação.
        Exclui entradas de categoria 'programa' (o nome do programa não
        precisa ser 'utilizado').
        """
        return [
            s for s in self.symbols
            if not s.utilizada and s.categoria != "programa"
        ]

    def obter_parametros(self, nome_procedimento: str) -> list[SymbolEntry]:
        """Retorna os parâmetros formais de um procedimento (na ordem de inserção).

        Busca o símbolo do procedimento, identifica seu escopo de declaração,
        e retorna todos os SymbolEntry com categoria='parametro' cujo escopo
        é o do procedimento + 1 (pois os parâmetros são inseridos no escopo
        interno do procedimento).

        Args:
            nome_procedimento: Lexema do identificador do procedimento.

        Returns:
            Lista de SymbolEntry dos parâmetros, na ordem de declaração.
            Lista vazia se o procedimento não existir ou não tiver parâmetros.
        """
        proc = self.buscar(nome_procedimento)
        if proc is None or proc.categoria != "procedimento":
            return []

        escopo_params = proc.escopo + 1
        return [
            s for s in self.symbols
            if s.categoria == "parametro" and s.escopo == escopo_params
        ]
