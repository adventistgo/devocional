#!/usr/bin/env python3
"""Crea wordpress/devocional_wordpress.xml (formato de importación de WordPress) desde devocionales.json.

Uso:  python3 wordpress/generar_wxr.py [--anio 2026] [--autor usuario_wp] [--sitio https://...]
En WordPress: Herramientas → Importar → WordPress → subir el .xml (asignar el autor y aceptar).

Cada día es una entrada de la categoría «Devocional», con comentarios abiertos, fechada en su día
del año: lo que ya pasó queda publicado y lo que falta queda programado (WordPress lo publica solo).
"""
import argparse, json, pathlib, urllib.parse, html
from datetime import datetime

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def texto_whatsapp(e, sitio):
    return ("*Bienvenido, Espíritu Santo*\n📅 " + f"{e['dia']} de {MESES[e['mesNum']]}" + "\n\n"
            + f"*{e['titulo']}*\n\n_“{e['versiculo']}”_\n{e['cita']}\n\n"
            + "\n\n".join(e["meditacion"]) + "\n\n"
            + f"🙏 *Una oración para hoy:*\n_{e['oracion']}_\n\n"
            + "📖 Lee y escucha la meditación de cada día:\n" + sitio)


def contenido(e, sitio):
    h = html.escape
    b = []
    b.append('<!-- wp:paragraph {"className":"devo-fecha"} -->\n'
             f'<p class="devo-fecha">{e["dia"]} de {MESES[e["mesNum"]]}</p>\n<!-- /wp:paragraph -->')
    b.append('<!-- wp:quote {"className":"devo-versiculo"} -->\n<blockquote class="wp-block-quote devo-versiculo">'
             f'<!-- wp:paragraph -->\n<p>“{h(e["versiculo"])}”</p>\n<!-- /wp:paragraph --><cite>{h(e["cita"])}</cite></blockquote>\n<!-- /wp:quote -->')
    if e.get("audio"):
        b.append(f'<!-- wp:audio -->\n<figure class="wp-block-audio"><audio controls src="{h(e["audio"])}"></audio></figure>\n<!-- /wp:audio -->')
    for p in e["meditacion"]:
        b.append(f'<!-- wp:paragraph -->\n<p>{h(p)}</p>\n<!-- /wp:paragraph -->')
    b.append('<!-- wp:group {"className":"devo-oracion"} -->\n<div class="wp-block-group devo-oracion">'
             '<!-- wp:heading {"level":3} -->\n<h3 class="wp-block-heading">Una oración para hoy</h3>\n<!-- /wp:heading -->'
             f'<!-- wp:paragraph -->\n<p><em>{h(e["oracion"])}</em></p>\n<!-- /wp:paragraph --></div>\n<!-- /wp:group -->')
    wa = "https://wa.me/?text=" + urllib.parse.quote(texto_whatsapp(e, sitio))
    b.append('<!-- wp:buttons {"className":"devo-compartir"} -->\n<div class="wp-block-buttons devo-compartir">'
             '<!-- wp:button {"className":"devo-wa"} -->\n<div class="wp-block-button devo-wa">'
             f'<a class="wp-block-button__link wp-element-button" href="{h(wa)}" target="_blank" rel="noopener">Compartir por WhatsApp</a>'
             '</div>\n<!-- /wp:button --></div>\n<!-- /wp:buttons -->')
    return "\n\n".join(b)


def cdata(s):
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anio", type=int, default=2026)
    ap.add_argument("--autor", default="jcuellar_devocional")
    ap.add_argument("--sitio", default="https://bienvenidoespiritusanto.com/")
    a = ap.parse_args()
    datos = json.load(open(RAIZ / "devocionales.json", encoding="utf-8"))["entradas"]
    items = []
    for n, e in enumerate(datos, 1):
        fecha = datetime(a.anio, e["mesNum"], e["dia"], 5, 0, 0).strftime("%Y-%m-%d %H:%M:%S")
        slug = f"{e['dia']}-de-{MESES[e['mesNum']]}"
        items.append(f"""	<item>
		<title>{cdata(e['titulo'])}</title>
		<dc:creator>{cdata(a.autor)}</dc:creator>
		<description></description>
		<content:encoded>{cdata(contenido(e, a.sitio))}</content:encoded>
		<excerpt:encoded>{cdata(f"{e['dia']} de {MESES[e['mesNum']]} · {e['cita']}")}</excerpt:encoded>
		<wp:post_id>{1000 + n}</wp:post_id>
		<wp:post_date>{cdata(fecha)}</wp:post_date>
		<wp:post_date_gmt>{cdata(fecha)}</wp:post_date_gmt>
		<wp:comment_status>{cdata('open')}</wp:comment_status>
		<wp:ping_status>{cdata('closed')}</wp:ping_status>
		<wp:post_name>{cdata(slug)}</wp:post_name>
		<wp:status>{cdata('publish')}</wp:status>
		<wp:post_parent>0</wp:post_parent>
		<wp:menu_order>0</wp:menu_order>
		<wp:post_type>{cdata('post')}</wp:post_type>
		<wp:post_password>{cdata('')}</wp:post_password>
		<wp:is_sticky>0</wp:is_sticky>
		<category domain="category" nicename="devocional">{cdata('Devocional')}</category>
		<category domain="category" nicename="{MESES[e['mesNum']]}">{cdata(MESES[e['mesNum']].capitalize())}</category>
	</item>""")
    cats = ['	<wp:category><wp:term_id>1</wp:term_id><wp:category_nicename><![CDATA[devocional]]></wp:category_nicename>'
            '<wp:category_parent><![CDATA[]]></wp:category_parent><wp:cat_name><![CDATA[Devocional]]></wp:cat_name></wp:category>']
    for i, m in enumerate(MESES[1:], 2):
        cats.append(f'	<wp:category><wp:term_id>{i}</wp:term_id><wp:category_nicename><![CDATA[{m}]]></wp:category_nicename>'
                    f'<wp:category_parent><![CDATA[devocional]]></wp:category_parent><wp:cat_name><![CDATA[{m.capitalize()}]]></wp:cat_name></wp:category>')
    xml = f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0"
	xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/"
	xmlns:content="http://purl.org/rss/1.0/modules/content/"
	xmlns:wfw="http://wellformedweb.org/CommentAPI/"
	xmlns:dc="http://purl.org/dc/elements/1.1/"
	xmlns:wp="http://wordpress.org/export/1.2/">
<channel>
	<title>Bienvenido, Espíritu Santo</title>
	<link>{a.sitio}</link>
	<description>Meditación diaria</description>
	<language>es</language>
	<wp:wxr_version>1.2</wp:wxr_version>
	<wp:base_site_url>{a.sitio}</wp:base_site_url>
	<wp:base_blog_url>{a.sitio}</wp:base_blog_url>
	<wp:author><wp:author_id>1</wp:author_id><wp:author_login>{cdata(a.autor)}</wp:author_login><wp:author_display_name>{cdata('Bienvenido, Espíritu Santo')}</wp:author_display_name></wp:author>
{chr(10).join(cats)}
{chr(10).join(items)}
</channel>
</rss>
"""
    salida = RAIZ / "wordpress" / "devocional_wordpress.xml"
    salida.write_text(xml, encoding="utf-8")
    print(f"{len(items)} entradas → {salida} ({salida.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
