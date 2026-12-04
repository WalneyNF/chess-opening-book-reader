# WMK — Conversor de conhecimento para EVA

Extensão experimental por **Walney Moreira Klein**, preservando os créditos e a licença GPL-3.0 do projeto original.

- [Conversor gráfico ABK / BIN / PGN / ZIP](wmk-converter/README.md)
- [Instalação Windows](wmk-converter/INSTALAR.bat)
- [Inicialização](wmk-converter/INICIAR.bat)
- [Testes automatizados](wmk-converter/test_converter.py)

Exporta datasets de imitação para EVA Chess-Lab-Web, variantes PGN de ABK e livros Polyglot derivados de PGN/ABK. Veja as limitações no manual. O suporte experimental do conversor é separado dos leitores JavaScript originais descritos abaixo.

---

# chess-opening-book-reader

Forked from [chess-tools](https://github.com/johnfontaine/chess-tools), the goal of this project is to provide an easy way to parse opening books of various formats. 

## Installation

```
npm install chess-opening-book-reader
```

## Usage

```js
const buffer = somethingThatReturnsArrayBuffer()
import { OpeningBooks } from 'chess-opening-book-reader'
let parser = new OpeningBooks.CTG.CTGParser()
parser.on('batch', (batch) => {
  // process batch of entries
  // e.g. index them somewhere
})
parser.on('progress', (percentage) => {
  // show percentage in UI
})
await parser.parse(buffer)
```

## Supported Formats:

- [x] CTG - used by products such as Chessbase
- [x] Polyglot - used by a number of open source projects

Todo:
- ABK - used by products such as Arena
- EPD
- ECO

## References

Note: Sample Files are believed to be in the public domain or licensed under GPL. Sources are provided below.

- Chess Programming Wiki
  - https://chessprogramming.wikispaces.com/

- ABK Format
  - https://chessprogramming.wikispaces.com/ABK

- Polyglot Format
  - Sample File https://github.com/michaeldv/donna_opening_books/raw/master/gm2001.bin

- CTG Format
  - Forum post http://rybkaforum.net/cgi-bin/rybkaforum/topic_show.pl?tid=2319
  - Archive https://web.archive.org/web/20210129162445/http://rybkaforum.net/cgi-bin/rybkaforum/topic_show.pl?tid=2319

- CTGReader
  - https://github.com/sshivaji/ctgreader/
  - Sample file http://americanfoot.free.fr/echecs/ctg-thematique.htm

- EPD
  - https://www.chessprogramming.org/Extended_Position_Description

- ECO
  - https://www.chessprogramming.org/ECO
  - Sample ftp://ftp.cs.kent.ac.uk/pub/djb/pgn-extract/eco.pgn

- Winboard/ XBoard Protocol
  - https://www.gnu.org/software/xboard/engine-intf.html

- UCI
  - https://chessprogramming.wikispaces.com/UCI
