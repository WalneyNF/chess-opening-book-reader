"""WMK Knowledge Converter 0.1 — GPL-3.0. Walney Moreira Klein.
Conversor independente; requer python-chess. Não modifica os originais."""
import collections, hashlib, io, json, pathlib, queue, struct, threading, zipfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import chess
import chess.pgn
import chess.polyglot

MAX_BYTES = 128 * 1024 * 1024
MAX_ROWS = 200000

def read_bytes(path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Arquivo excede 128 MiB")
    return path.read_bytes()

def pgn_sources(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            members = [i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".pgn")]
            if sum(i.file_size for i in members) > MAX_BYTES:
                raise ValueError("PGNs descompactados excedem 128 MiB")
            for i in members:
                yield i.filename, z.read(i)
    else:
        yield path.name, read_bytes(path)

def games_from(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    stream = io.StringIO(text)
    while True:
        game = chess.pgn.read_game(stream)
        if game is None:
            return
        yield game

def abk_records(data, max_depth=80):
    """Retorna posição ANTES da jogada, jogada, estatísticas e caminho.
    Ponteiros em índices de registros, não offsets em bytes."""
    if len(data) < 901 * 28 or len(data) % 28:
        raise ValueError("ABK: tamanho incompatível com registros de 28 bytes")
    count = len(data) // 28
    board = chess.Board()
    seen = set()
    def walk(index, path):
        while index not in (-1, 0):
            if not 900 <= index < count or index in seen:
                raise ValueError("ABK: ponteiro inválido, ciclo ou nó compartilhado: " + str(index))
            seen.add(index)
            a,b,p,priority,games,wins,losses,flags,child,sibling = struct.unpack_from("<BBBBIIIIii", data, index*28)
            if a > 63 or b > 63 or p > 4:
                raise ValueError("ABK: movimento inválido no registro " + str(index))
            move = chess.Move(a,b,promotion=[None,chess.ROOK,chess.KNIGHT,chess.BISHOP,chess.QUEEN][p])
            if move not in board.legal_moves:
                raise ValueError("ABK: jogada ilegal no registro " + str(index) + ": " + move.uci())
            record = dict(fen=board.fen(), move=move.uci(), games=games, wins=wins,
                          losses=losses, priority=priority, flags=flags, address=index,
                          path=path+[move.uci()], leaf=child in (-1,0) or len(path)+1>=max_depth)
            yield record
            if not record["leaf"]:
                board.push(move)
                yield from walk(child, record["path"])
                board.pop()
            index = sibling
    yield from walk(900, [])

def poly_move(board, move):
    to = move.to_square
    if board.is_castling(move):
        to = chess.square(7 if board.is_kingside_castling(move) else 0, chess.square_rank(move.from_square))
    return to | (move.from_square << 6) | (((move.promotion-1) if move.promotion else 0) << 12)

def write_bin(path, weights):
    with path.open("wb") as f:
        for (key,move),weight in sorted(weights.items()):
            f.write(struct.pack(">QHHI",key,move,min(65535,max(1,weight)),0))

def convert(paths, destination, player="", stride=2, limit=20000, opening=24, log=print):
    if not 1<=stride<=100 or not 1<=limit<=MAX_ROWS or not 1<=opening<=80:
        raise ValueError("Parâmetros fora dos limites")
    destination.mkdir(parents=True,exist_ok=False)
    rows, fingerprints, weights = [], set(), collections.Counter()
    report = dict(games=0, duplicate_games=0, invalid_games=0, positions=0, books=0, errors=[])
    bookout = (destination/"books.jsonl").open("w",encoding="utf8")
    pgnout = (destination/"variantes-abk.pgn").open("w",encoding="utf8")
    def weight(fen, uci, n):
        board = chess.Board(fen)
        move = chess.Move.from_uci(uci)
        weights[chess.polyglot.zobrist_hash(board),poly_move(board,move)] += max(1,n)
    def emit_book(record):
        bookout.write(json.dumps(record,ensure_ascii=False)+"\n")
        report["books"] += 1
    try:
        for path in map(pathlib.Path,paths):
            log("Importando "+path.name)
            try:
                ext = path.suffix.lower()
                if ext == ".abk":
                    # Valida toda a árvore selecionada antes de exportar.
                    records = list(abk_records(read_bytes(path),opening))
                    for r in records:
                        emit_book(dict(source=path.name,**r))
                        weight(r["fen"],r["move"],r["games"])
                        if r["leaf"]:
                            game=chess.pgn.Game()
                            game.headers["Event"]="Variante ABK: "+path.name
                            game.headers["Result"]="*"
                            node=game
                            for u in r["path"]:
                                node=node.add_variation(chess.Move.from_uci(u))
                            pgnout.write(str(game)+"\n\n")
                elif ext == ".bin":
                    data=read_bytes(path)
                    if len(data)%16:
                        raise ValueError("BIN: tamanho não múltiplo de 16")
                    for key,move,w,learn in struct.iter_unpack(">QHHI",data):
                        emit_book(dict(source=path.name,hash=f"{key:016x}",encoded_move=move,weight=w,learn=learn))
                    log("BIN exportado como registros hash; não é possível recuperar todos os FENs a partir do hash.")
                elif ext in (".pgn",".zip"):
                    for name,data in pgn_sources(path):
                        for game in games_from(data):
                            if game.errors or game.board().chess960 or not game.board().is_valid():
                                report["invalid_games"]+=1
                                continue
                            moves=list(game.mainline_moves())
                            board=game.board()
                            ident=hashlib.sha256((board.fen()+" "+" ".join(m.uci() for m in moves)).encode()).hexdigest()
                            if ident in fingerprints:
                                report["duplicate_games"]+=1
                                continue
                            fingerprints.add(ident)
                            report["games"]+=1
                            for i,m in enumerate(moves):
                                fen=board.fen()
                                who=game.headers.get("White" if board.turn else "Black","")
                                if not player or player.casefold() in who.casefold():
                                    if i<opening:
                                        weight(fen,m.uci(),1)
                                    # stride por turno de cada cor, para não excluir todas as pretas.
                                    if len(rows)<limit and (i//2)%stride==0:
                                        rows.append(dict(fen=fen,best_move=m.uci(),played_move=m.uci(),
                                            source_game=ident,source="pgn:imitation",player=who,
                                            source_file=path.name+"/"+name,result=game.headers.get("Result","*")))
                                board.push(m)
                else:
                    raise ValueError("Formato não suportado nesta versão: "+ext)
            except Exception as exc:
                report["errors"].append({"file":path.name,"error":str(exc)})
                log("ERRO: "+str(exc))
    finally:
        bookout.close()
        pgnout.close()
    report["positions"]=len(rows)
    report["groups"]=len({r["source_game"] for r in rows})
    report["book_moves"]=len(weights)
    report["dataset_kind"]="imitation; best_move representa lance humano, não avaliação Stockfish"
    (destination/"dataset-pgn.json").write_text(json.dumps(rows,ensure_ascii=False),encoding="utf8")
    write_bin(destination/"opening.bin",weights)
    (destination/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    log(json.dumps(report,ensure_ascii=False,indent=2))
    return report

def main():
    import datetime
    root=tk.Tk()
    root.title("WMK / EVA Knowledge Converter 0.1")
    root.geometry("880x650")
    root.minsize(680,500)
    frame=ttk.Frame(root,padding=16);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="EVA Knowledge Converter",font=("Segoe UI",20,"bold")).pack(anchor="w")
    ttk.Label(frame,text="ABK / BIN / PGN / ZIP → conhecimento local").pack(anchor="w")
    files=[]
    status=tk.StringVar(value="Nenhum arquivo selecionado")
    def choose():
        chosen=filedialog.askopenfilenames(filetypes=[("Conhecimento de xadrez","*.abk *.bin *.pgn *.zip"),("Todos","*.*")])
        if chosen:
            files[:]=chosen
            status.set(str(len(files))+" arquivo(s): "+", ".join(pathlib.Path(f).name for f in files))
    ttk.Button(frame,text="Selecionar arquivos",command=choose).pack(anchor="w",pady=8)
    ttk.Label(frame,textvariable=status,wraplength=800).pack(anchor="w")
    fields=ttk.Frame(frame);fields.pack(fill="x",pady=12)
    values={}
    for i,(key,label,default) in enumerate([("player","Jogador (vazio = todos)",""),("stride","Amostragem por turno","2"),("limit","Limite de exemplos PGN","20000"),("opening","Profundidade do livro (meios-lances)","24")]):
        ttk.Label(fields,text=label).grid(row=i,column=0,sticky="w",pady=3)
        v=tk.StringVar(value=default);values[key]=v
        ttk.Entry(fields,textvariable=v,width=32).grid(row=i,column=1,sticky="ew",padx=12)
    fields.columnconfigure(1,weight=1)
    text=tk.Text(frame,wrap="word",height=16);text.pack(fill="both",expand=True)
    q=queue.Queue()
    def pump():
        while not q.empty():
            kind,msg=q.get()
            text.insert("end",msg+"\n");text.see("end")
            if kind=="done":
                run.configure(state="normal")
        root.after(100,pump)
    def start():
        if not files:
            messagebox.showwarning("Arquivos","Selecione os arquivos.");return
        folder=filedialog.askdirectory(title="Pasta onde criar os resultados")
        if not folder:return
        try:
            args=(values["player"].get(),int(values["stride"].get()),int(values["limit"].get()),int(values["opening"].get()))
        except ValueError:
            messagebox.showerror("Parâmetros","Informe números inteiros.");return
        dest=pathlib.Path(folder)/("eva-knowledge-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        selected=files.copy()
        run.configure(state="disabled")
        def worker():
            try:
                convert(selected,dest,*args,log=lambda s:q.put(("log",s)))
                q.put(("done","Resultados: "+str(dest)+" — confira report.json antes de usar."))
            except Exception as exc:
                q.put(("done","Falha: "+str(exc)))
        threading.Thread(target=worker,daemon=True).start()
    run=ttk.Button(frame,text="Converter e gerar conhecimento",command=start);run.pack(anchor="w",pady=10)
    root.after(100,pump)
    root.mainloop()

if __name__=="__main__":
    main()
