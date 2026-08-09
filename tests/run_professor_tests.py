import os
import sys

# Adiciona o diretório raiz ao PYTHONPATH para permitir imports do compiler
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from services.lexical_services import analyze_lexical
from compiler.analysis.parser import Parser

TEST_DIR = os.path.join("tests", "sintaticao_semantica")

def main():
    if not os.path.exists(TEST_DIR):
        print(f"Diretório não encontrado: {TEST_DIR}")
        return

    # Pega todos os arquivos .fct e ordena
    arquivos = sorted([f for f in os.listdir(TEST_DIR) if f.endswith(".fct")])
    
    if not arquivos:
        print("Nenhum arquivo .fct encontrado no diretório.")
        return

    for arquivo in arquivos:
        caminho_completo = os.path.join(TEST_DIR, arquivo)
        print("="*60)
        print(f"[TESTANDO]: {arquivo}")
        print("="*60)
        
        try:
            with open(caminho_completo, "r", encoding="utf-8") as f:
                codigo = f.read()
                
            # 1. Análise Léxica
            resultado_lexico = analyze_lexical(codigo)
            
            if resultado_lexico["has_errors"]:
                print("[ERRO] ERROS LÉXICOS ENCONTRADOS:")
                for erro in resultado_lexico["errors"]:
                    # As chaves geradas pelo scanner são 'linha', 'coluna', 'mensagem'
                    if "linha" in erro:
                        print(f"   [Linha {erro['linha']}, Coluna {erro['coluna']}] {erro['mensagem']}")
                    elif "Linha" in erro: # Fallback caso a UI injete
                        print(f"   [Linha {erro['Linha']}, Coluna {erro['Coluna Inicial']}] {erro['Erro']}")
                    else:
                        print(f"   {erro}")
            else:
                # 2. Análise Sintática/Semântica
                parser = Parser(resultado_lexico["tokens"])
                erros_sintaticos = parser.parse()
                
                tem_erro = False
                tem_sucesso = False
                
                for msg in erros_sintaticos:
                    if "Análise sintática concluída com sucesso" in msg:
                        tem_sucesso = True
                    else:
                        tem_erro = True
                        print(f"[ERRO]: {msg}")
                
                if not tem_erro and tem_sucesso:
                    print("[OK] SUCESSO: Nenhum erro sintático ou semântico!")
                
        except Exception as e:
            print(f"[FATAL] ERRO INESPERADO AO PROCESSAR O ARQUIVO: {e}")
        
        print("\n")

if __name__ == "__main__":
    main()
