#!/usr/bin/env python3
"""Lê o feed do Substack e acrescenta os textos novos em blog/posts.js.

Regras de segurança:
- só ACRESCENTA edições novas (a menos que UPDATE_EXISTING=true);
- nunca apaga nada;
- se algo parecer errado (feed fora do ar, texto vazio, posts.js em formato inesperado), não mexe no arquivo.
Variáveis opcionais: FEED_URL, FEED_FILE (teste local), DRY_RUN=true (só mostra o que faria), UPDATE_EXISTING=true.
"""
import os, re, sys, json, html, urllib.request, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from datetime import datetime, timezone

FEED_URL = os.environ.get("FEED_URL", "https://salvejack.substack.com/feed")
POSTS_JS = os.environ.get("POSTS_JS", "blog/posts.js")
INDEX_HTML = os.environ.get("INDEX_HTML", "blog/index.html")
DRY = os.environ.get("DRY_RUN", "").lower() == "true"
UPDATE = os.environ.get("UPDATE_EXISTING", "").lower() == "true"
CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"
SKIP_CLASSES = ("subscription-widget", "captioned-image", "button-wrapper", "footnote", "paywall", "share-")
SKIP_TAGS = {"figure", "form", "button", "svg", "iframe", "script", "style", "noscript"}
BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li"}
VOID = {"br", "img", "input", "source", "hr", "meta", "link"}


def fail(msg):
    print("ERRO:", msg)
    sys.exit(1)


class Extrator(HTMLParser):
    """Pega só o texto dos parágrafos; ignora imagens, botões e caixas de assinatura."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paras, self.cur, self.skip_tag, self.skip_depth = [], None, None, 0

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            if tag == "br" and self.cur is not None and not self.skip_tag:
                self.cur.append("\n")
            return
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth += 1
            return
        classes = dict(attrs).get("class", "") or ""
        if tag in SKIP_TAGS or any(c in classes for c in SKIP_CLASSES):
            self.skip_tag, self.skip_depth = tag, 1
            return
        if tag in BLOCKS:
            self.cur = ["– "] if tag == "li" else []

    def handle_endtag(self, tag):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth -= 1
                if self.skip_depth == 0:
                    self.skip_tag = None
            return
        if tag in BLOCKS and self.cur is not None:
            self.paras.append("".join(self.cur))
            self.cur = None

    def handle_data(self, data):
        if self.cur is not None and not self.skip_tag:
            self.cur.append(data)


def limpar(s):
    s = s.replace("\u00a0", " ").replace("\u200b", "").replace("\u00ad", "")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" ?\n ?", "\n", s)
    return s.strip()


def uma_linha(s):
    return re.sub(r"\s+", " ", (s or "").replace("\u00a0", " ")).strip()


def paragrafos(html_texto):
    e = Extrator()
    e.feed(html_texto)
    out = []
    for p in e.paras:
        for q in re.split(r"\n{2,}", limpar(p)):
            if q.strip() and q.strip() != "–":
                out.append(q.strip())
    return out


def ler_feed():
    if os.environ.get("FEED_FILE"):
        return open(os.environ["FEED_FILE"], "rb").read()
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (compatible; SalveJackBlog/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except Exception as ex:
        fail(f"não consegui abrir o feed ({ex}). Nada foi alterado.")


def posts_do_feed(xml_bytes):
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as ex:
        fail(f"o feed não é um XML válido ({ex}). Nada foi alterado.")
    tz = ZoneInfo("America/Sao_Paulo")
    out = []
    for it in root.iter("item"):
        titulo = uma_linha(it.findtext("title"))
        link = it.findtext("link") or ""
        m = re.search(r"/p/([^/?#]+)", link)
        if not (titulo and m and it.findtext("pubDate")):
            print("  ignorado (sem título, link ou data):", titulo or link)
            continue
        slug = m.group(1)
        guid = (it.findtext("guid") or "").strip()
        sub = uma_linha(html.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or "")))
        if len(sub) > 180:
            sub = ""  # provavelmente é um trecho do texto, não um subtítulo
        corpo = paragrafos(it.findtext(CONTENT_NS) or "")
        if sum(len(x) for x in corpo) < 40:
            print("  ignorado (texto vazio ou curto demais):", titulo)
            continue
        data = parsedate_to_datetime(it.findtext("pubDate")).astimezone(tz).strftime("%Y-%m-%d")
        out.append({"id": guid if guid.isdigit() else "", "slug": slug, "date": data, "sub": sub, "title": titulo, "body": corpo})
    return out


def ler_posts_js():
    txt = open(POSTS_JS, encoding="utf-8").read()
    m = re.search(r"window\.SJ_POSTS\s*=\s*(\[.*\])\s*;", txt, re.S)
    if not m:
        fail(f"{POSTS_JS} não tem o formato esperado. Nada foi alterado.")
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as ex:
        fail(f"{POSTS_JS} não está em JSON válido ({ex}). Nada foi alterado.")


def salvar(posts):
    cab = ('/* Gerado a partir do Substack. Cada edição: date (AAAA-MM-DD), sub (subtítulo), title e body (parágrafos).\n'
           '   O primeiro parágrafo aparece sempre; os demais só depois de "ler tudo". Atualizado automaticamente. */\n'
           'window.SJ_POSTS=[\n')
    with open(POSTS_JS, "w", encoding="utf-8") as f:
        f.write(cab + ",\n".join(json.dumps(p, ensure_ascii=False) for p in posts) + "\n];\n")


def atualizar_versao():
    """Troca o número depois de posts.js?v= para os celulares não usarem uma cópia antiga guardada."""
    try:
        h = open(INDEX_HTML, encoding="utf-8").read()
    except OSError:
        return
    novo = re.sub(r"posts\.js\?v=\w+", "posts.js?v=" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M"), h)
    if novo != h:
        open(INDEX_HTML, "w", encoding="utf-8").write(novo)


def main():
    existentes = ler_posts_js()
    por_slug = {p.get("slug"): p for p in existentes}
    feed = posts_do_feed(ler_feed())
    print(f"{len(feed)} texto(s) válido(s) no feed; {len(existentes)} já no site.")
    novos = atualizados = 0
    for p in feed:
        atual = por_slug.get(p["slug"])
        if atual is None:
            existentes.append(p); novos += 1
            print(f"  NOVO: {p['date']} {p['title']} | subtítulo: {p['sub']!r} | {len(p['body'])} parágrafo(s)")
        elif UPDATE and any(atual.get(k) != p[k] for k in ("title", "sub", "body", "date")):
            dif = [k for k in ("title", "sub", "body", "date") if atual.get(k) != p[k]]
            atual.update({k: p[k] for k in ("title", "sub", "body", "date")})
            atualizados += 1
            print(f"  ATUALIZADO: {p['date']} {p['title']} | mudou: {', '.join(dif)}")
    existentes.sort(key=lambda x: (x["date"], x.get("id") or ""), reverse=True)
    print(f"Resumo: {novos} novo(s), {atualizados} atualizado(s).")
    if not (novos or atualizados):
        print("Nada a fazer.")
        return
    if DRY:
        print("Modo de teste: nada foi gravado.")
        return
    salvar(existentes)
    atualizar_versao()
    print("posts.js atualizado.")


main()
