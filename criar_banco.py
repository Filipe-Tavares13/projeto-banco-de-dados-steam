import json
import sqlite3
from pathlib import Path

pasta = Path(__file__).parent
arquivo_json = pasta / "dados_organizados_steam.json"
arquivo_db = pasta / "steam_projeto.db"

with open(arquivo_json, "r", encoding="utf-8") as f:
    dados = json.load(f)

registros = list(dados.values()) if isinstance(dados, dict) else dados

conn = sqlite3.connect(arquivo_db)
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = ON;")

cursor.executescript("""
DROP TABLE IF EXISTS Desempenho_Comercial;
DROP TABLE IF EXISTS Jogo;
DROP TABLE IF EXISTS Empresa;

CREATE TABLE Empresa (
    id_empresa INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_empresa TEXT NOT NULL UNIQUE
);

CREATE TABLE Jogo (
    id_jogo INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    preco_dolares REAL NOT NULL DEFAULT 0.0,
    tempo_medio_horas REAL NOT NULL DEFAULT 0.0,
    id_developer INTEGER,
    id_publisher INTEGER,
    autopublicado INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (id_developer) REFERENCES Empresa(id_empresa),
    FOREIGN KEY (id_publisher) REFERENCES Empresa(id_empresa)
);

CREATE TABLE Desempenho_Comercial (
    id_desempenho INTEGER PRIMARY KEY AUTOINCREMENT,
    id_jogo INTEGER NOT NULL UNIQUE,
    avaliacoes_positivas INTEGER NOT NULL DEFAULT 0,
    avaliacoes_negativas INTEGER NOT NULL DEFAULT 0,
    faixa_donos TEXT,
    FOREIGN KEY (id_jogo) REFERENCES Jogo(id_jogo)
);
""")

def obter_ou_criar_empresa(nome):
    if not nome or not str(nome).strip():
        nome = "Não informado"
    nome = str(nome).strip()
    cursor.execute("INSERT OR IGNORE INTO Empresa (nome_empresa) VALUES (?)", (nome,))
    cursor.execute("SELECT id_empresa FROM Empresa WHERE nome_empresa = ?", (nome,))
    return cursor.fetchone()[0]

for item in registros:
    appid = int(item.get("appid"))
    nome = item.get("name") or "Sem nome"
    dev = item.get("developer") or "Não informado"
    pub = item.get("publisher") or dev

    preco_raw = item.get("price", 0)
    preco = float(preco_raw) / 100 if isinstance(preco_raw, str) and preco_raw.isdigit() else float(preco_raw or 0)

    tempo_raw = item.get("average_forever", 0)
    tempo = float(tempo_raw or 0)

    id_dev = obter_ou_criar_empresa(dev)
    id_pub = obter_ou_criar_empresa(pub)
    autopublicado = 1 if str(dev).strip().lower() == str(pub).strip().lower() else 0

    cursor.execute("""
        INSERT OR REPLACE INTO Jogo (
            id_jogo, nome, preco_dolares, tempo_medio_horas,
            id_developer, id_publisher, autopublicado
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (appid, nome, preco, tempo, id_dev, id_pub, autopublicado))

    cursor.execute("""
        INSERT OR REPLACE INTO Desempenho_Comercial (
            id_jogo, avaliacoes_positivas, avaliacoes_negativas, faixa_donos
        ) VALUES (?, ?, ?, ?)
    """, (
        appid,
        int(item.get("positive") or 0),
        int(item.get("negative") or 0),
        str(item.get("owners") or "Não informado")
    ))

conn.commit()
conn.close()
print(f"Banco criado com sucesso em: {arquivo_db}")