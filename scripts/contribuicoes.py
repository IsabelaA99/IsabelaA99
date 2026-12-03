"""Gera os gráficos de contribuições em SVG dentro do próprio repositório."""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

USER = "IsabelaA99"
TEMAS = {
    "assets/contribuicoes.svg": ("none", "#C0B1DC", "#80709F", "#F2ECE6", "#51466B"),
    "assets/contribuicoes-neon.svg": ("#150E2B", "#FFD1E8", "#FF5FA8", "#FFFFFF", "#5B3A7A"),
}


def buscar():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": USER},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.load(r)
    if resp.get("errors"):
        sys.exit(f"Erro da API: {resp['errors']}")
    semanas = resp["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    dias = [(d["date"], d["contributionCount"]) for s in semanas for d in s["contributionDays"]]
    return dias[-30:]


def desenhar(dias, fundo, texto, linha, ponto, grade):
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="240" viewBox="0 0 840 240" '
         'role="img" aria-label="Contribuições nos últimos 30 dias" '
         'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
         f'<rect width="840" height="240" rx="14" fill="{fundo}"/>',
         f'<text x="24" y="32" font-size="15" font-weight="600" fill="{texto}">Contribuições · últimos 30 dias</text>']
    if not dias:
        s.append(f'<text x="420" y="135" font-size="14" text-anchor="middle" fill="{texto}">'
                 'O gráfico aparece após a primeira execução do workflow.</text>')
    else:
        total = sum(n for _, n in dias)
        topo = max(max(n for _, n in dias), 4)
        s.append(f'<text x="816" y="32" font-size="13" text-anchor="end" fill="{texto}">total: {total}</text>')
        for i in range(5):
            y = 200 - i * 35
            s.append(f'<path d="M52 {y}H816" stroke="{grade}" stroke-width="1"/>'
                     f'<text x="42" y="{y + 4}" font-size="11" text-anchor="end" fill="{texto}">{round(topo * i / 4)}</text>')
        passo = 764 / max(len(dias) - 1, 1)
        pts = [(52 + i * passo, 200 - n / topo * 140) for i, (_, n) in enumerate(dias)]
        caminho = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        s.append(f'<polygon points="52,200 {caminho} {pts[-1][0]:.1f},200" fill="{linha}" opacity="0.25"/>')
        s.append(f'<polyline points="{caminho}" fill="none" stroke="{linha}" stroke-width="3" stroke-linejoin="round"/>')
        for i, ((data, _), (x, y)) in enumerate(zip(dias, pts)):
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{ponto}"/>')
            if i % 5 == 0:
                d = dt.date.fromisoformat(data)
                s.append(f'<text x="{x:.1f}" y="222" font-size="11" text-anchor="middle" fill="{texto}">{d:%d/%m}</text>')
    s.append("</svg>")
    return "".join(s)


def inserir_no_readme(caminho="README.md"):
    """Só mostra o gráfico no README depois que ele existe com dados reais."""
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    arquivo = "contribuicoes-neon.svg" if "v2-topo" in texto else "contribuicoes.svg"
    bloco = (f'<!--GRAFICO-->\n<img src="assets/{arquivo}" width="100%" '
             'alt="Gráfico de contribuições dos últimos 30 dias" />\n<!--/GRAFICO-->')
    novo = re.sub(r"<!--GRAFICO-->.*?<!--/GRAFICO-->", lambda _: bloco, texto, flags=re.S)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(novo)


if __name__ == "__main__":
    dias = buscar()
    for arquivo, cores in TEMAS.items():
        with open(arquivo, "w", encoding="utf-8") as f:
            f.write(desenhar(dias, *cores))
    inserir_no_readme()
