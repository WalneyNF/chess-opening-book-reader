# WMK / EVA Knowledge Converter 0.1 experimental

Créditos: Walney Moreira Klein (extensão experimental), GM Cheems e John Fontaine (projeto original). Licença do fork: GPL-3.0. Dependência python-chess; verificar licenças dos livros e partidas antes de redistribuir.

## Windows
Baixe o fork, abra wmk-converter, execute INSTALAR.bat uma vez (Python 3 e internet para instalar dependências). Depois INICIAR.bat. A interface Tkinter roda localmente, sem servidor. Os originais não são alterados.

Selecione os arquivos ABK, BIN, PGN ou ZIP (contendo PGNs). Informe o nome do jogador para filtrar os lances dele ou deixe vazio. Use amostragem 2, limite 20000, profundidade 24 meios-lances. Clique Converter e escolha a pasta de saída. Para EVA 10.1, escolha Chess-Lab-Web; copie o dataset-pgn.json gerado para a raiz de Chess-Lab-Web com nome exclusivo, por exemplo dataset-kasparov.json. No Neural Studio, valide e treine cinco épocas. Não use o conjunto de teste para selecionar modelos repetidamente.

## Saídas
- dataset-pgn.json: exemplos de imitação FEN antes do lance, best_move e played_move em UCI, source_game SHA256 do jogo inteiro, origem e jogador. best_move aqui é lance humano observado, não avaliação de qualidade.
- books.jsonl: registros ABK com FEN, caminho, contadores originais; BIN com hash e movimento codificado. São dados de livro, não partidas reais.
- variantes-abk.pgn: variantes sintéticas com resultado *, até a profundidade selecionada. Não confundir com partidas históricas.
- opening.bin: livro Polyglot ordenado, derivado dos PGNs e ABKs; peso por frequência/contagem, saturado em 65535. Não copia os registros BIN importados.
- report.json: contagem de jogos, duplicatas, erros, exemplos e grupos. Confira erros antes de utilizar os resultados.

## Limites
ABK experimental, árvore a partir do índice 900; valida limites, ciclos e legalidade. Não houve teste com os três livros do usuário. BIN não contém FEN reversível: exportação bruta, não conversão integral BIN→PGN. CTG, OBK, EPD, ECO e exportação ABK ainda não implementados neste aplicativo. O leitor JS original continua no fork. ZIP limitado a 128 MiB de PGNs descompactados; não extrai arquivos para disco. PGN usa linha principal, não variantes anotadas. O limite de exemplos privilegia os primeiros jogos: amostragem balanceada será uma melhoria. Duplicatas de jogos são removidas pelo hash da sequência completa, mas posições repetidas permanecem para o treinador deduplicar. A divisão existente da EVA 10.1 por grupo é experimental e não garante generalização. O livro BIN não é carregado automaticamente pela engine EVA; integração UCI precisa ser implementada separadamente.

## Experimento recomendado
1. Importar somente Kasparov.zip, filtrar Kasparov, gerar dataset.
2. Validar no Studio, confirmar pelo menos três grupos após deduplicação.
3. Treinar e comparar loss de validação e teste com modelo inicial.
4. Importar o-deville.pgn em outro trabalho e criar modelo geral separado.
5. Comparar modelos em partidas completas com aberturas iguais e cores invertidas, livro desligado para medir aprendizado neural.
6. Futuramente: professor Stockfish em posições selecionadas, MultiPV, rede maior, busca alpha-beta, avaliação de finais e livro de abertura separado. Stockfish não deve jogar escondido pela EVA.

## Teste de fumaça
Execute `.venv\Scripts\python.exe -m unittest test_converter.py` na pasta wmk-converter após instalação. Testes sintéticos não substituem testes reais dos livros Arena.
