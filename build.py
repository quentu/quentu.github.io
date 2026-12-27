"""Regenerate static pages with Python 3.9+ and Pandoc."""
from datetime import date
from html import escape
from pathlib import Path
from string import Template
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from email.utils import formatdate
from datetime import datetime, timezone

SITE = "https://quentu.dev/"
urls = []
feed_items = []

os.chdir(Path(__file__).resolve().parent)
layout = Template(Path("layout.html.in").read_text(encoding="utf8"))
pages = {"index": "Home", "projects": "Projects", "blog": "Blog", "contact": "Contact"}


def icon(path):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'


external = icon('<path d="M5 19 19 5M6 5h13v13"/>')
arrow = icon('<path d="M3 12h18m-7-7 7 7-7 7"/>')
pin = icon('<path d="M20 10q0 5-8 12-8-7-8-12a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.8"/>')
github = icon('<path d="M9 22v-4c-4 1-4-2-6-3m12 7v-4q0-2-1-2c6-1 9-6 5-11l-.3-3-4 1.5q-3-.8-6 0L5 2v3c-4 5-1 10 5 11q-1 0-1 2"/>')
linkedin = icon('<rect x="2" y="2" width="20" height="20" rx="3"/><path d="M7 10v7M7 7h.1M11 17v-7m0 3c0-4 6-4 6 0v4"/>')
socials = f"""<div class="social"><a href="https://github.com/quentu">{github} GitHub</a>
<a href="https://www.linkedin.com/in/quentu/">{linkedin} LinkedIn</a></div>"""


def render(key, description, content, slug=None, title=None, project=None):
    root = "../" if slug or project else ""
    nav = ""
    for target, label in pages.items():
        current = ' aria-current="page"' if key == target else ""
        nav += f'<a href="{root}{target}.html"{current}>{label}</a>'
    output = Path(f"projects/{project}.html" if project else f"blog/{slug}.html" if slug else f"{key}.html")
    url = SITE + ("" if key == "index" else output.as_posix())
    urls.append(url)
    output.write_text(layout.substitute(
        title=escape(title or pages[key]) + " · Quentin Ustoy",
        description=escape(description), content=content, nav=nav,
        external=external, root=root, socials=socials, url=url, site=SITE, og_type="article" if slug else "website"), encoding="utf8")


projects = [
    ("UST-NET", "ust-net", "ust-net.webp", "Self-hosted infrastructure for virtualization, container orchestration, network storage, monitoring, and local AI workloads.",
     "Proxmox · Kubernetes · Docker · ZFS", "ust-net-homelab",
     "A personal infrastructure lab for experimenting with distributed systems, networking and storage. The current redesign separates low-power always-on services from on-demand AI compute.",
     "Proxmox hosts provide virtualization and a Talos Kubernetes environment for experimentation. ZFS provides storage and snapshots; monitoring uses Prometheus and Grafana."),
    ("UST-OVERSEER", "ust-overseer", "ust-overseer.webp", "Custom-built, low-power Linux system providing centralized monitoring, internal DNS, reverse proxying, and secure remote access.",
     "Linux · Prometheus · Grafana · Tailscale", "ust-net-homelab/blob/main/docs/hosts/ust-overseer.md",
     "A compact Linux system that provides shared network and management services for UST-NET.",
     "Technitium DNS, a reverse proxy, Tailscale subnet routing, Prometheus and Grafana provide centralized access and monitoring."),
    ("PyDash", "pydash", "pydash.png", "A lightweight terminal-based monitoring dashboard for collecting and visualizing system metrics and service health across remote Linux hosts.",
     "Python · FastAPI · Linux", "PyDash",
     "A command-line dashboard for viewing remote Linux system metrics and service status.",
     "The project uses Python and FastAPI to collect and present monitoring information."),
]
Path("projects").mkdir(exist_ok=True)

def project_cards(items, heading="h3"):
    cards = '<div class="cards">'
    for name, slug, image, desc, stack, path, overview, architecture in items:
        cards += f"""
        <a class="card" href="projects/{slug}.html">
          <img src="assets/{image}" alt="" loading="lazy">
          <{heading}>{name} {arrow}</{heading}><p>{desc}</p><small>{stack}</small>
        </a>"""
    return cards + "</div>"

for name, slug, image, desc, stack, path, overview, architecture in projects:
    render("projects", desc, f"""<article class="project-detail">
    <a class="back" href="../projects.html">← All projects</a>
    <h1>{name}</h1><p class="lead">{desc}</p>
    <img class="project-image" src="../assets/{image}" alt="{name} project photograph or screenshot">
    <small>{stack}</small>
    <div class="prose"><h2>Overview</h2><p>{overview}</p>
    <h2>Technical approach</h2><p>{architecture}</p></div>
    <div class="actions"><a class="button" href="https://github.com/quentu/{path}">View on GitHub {external}</a></div>
    </article>""", title=name, project=slug)

cards = project_cards(projects)

Path("blog").mkdir(exist_ok=True)
entries = []
generated = set()
for source in sorted(Path("posts").glob("*.md"), reverse=True):
    stamp, slug = source.stem[:10], source.stem[11:]
    day = date.fromisoformat(stamp)
    if not re.fullmatch(r"-[a-z0-9-]+", source.stem[10:]) or slug in generated:
        raise ValueError(f"Invalid or duplicate slug in {source}")
    generated.add(slug)
    heading, body = source.read_text(encoding="utf8").strip().split("\n", 1)
    if not heading.startswith("# ") or not body.strip():
        raise ValueError(f"Expected a title and body in {source}")
    title = heading[2:].strip()
    body = body.strip()
    categories = []
    if body.startswith("Categories: "):
        category_line, _, body = body.partition("\n")
        categories = [c.strip() for c in category_line[12:].split(",") if c.strip()]
        body = body.strip()
    if not body:
        raise ValueError(f"Missing body in {source}")
    intro = body.split("\n\n")[0]
    tags = '<div class="tags">' + ''.join(f'<span>{escape(c)}</span>' for c in categories) + '</div>' if categories else ''
    feed_items.append((title, slug, day, intro, categories))
    html = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--no-highlight"],
                          input=body, encoding="utf8", capture_output=True, check=True).stdout
    when = f'<time datetime="{stamp}">{day:%B} {day.day}, {day.year}</time>'
    render("blog", intro, f"""<article>
    <a class="back" href="../blog.html">← All posts</a>
    <h1>{escape(title)}</h1>{when}{tags}
    <div class="prose">{html}</div></article>""", slug, title)
    entries.append(f"""<a class="entry" href="blog/{slug}.html">
      <div>{when}<h3>{escape(title)}</h3><p>{escape(intro)}</p>{tags}</div>{arrow}</a>""")

# Remove obsolete generated articles after a rename or deletion.
for old in Path("blog").glob("*.html"):
    if old.stem not in generated and '<a class="back" href="../blog.html">' in old.read_text():
        old.unlink()

latest = f"""<section class="block"><div class="heading"><h2>Latest writing</h2>
<a href="blog.html">All posts {arrow}</a></div>{''.join(entries[:3]) or '<p>No posts yet.</p>'}</section>"""

bio = "I'm a Computer Science and Engineering graduate from UC Merced with interests in systems administration, DevOps, cybersecurity, and open-source intelligence."
render("index", bio, f"""
<section class="hero">
  <div>
    <div class="location">{pin} California, USA</div>
    <h1>Quentin Ustoy<span>.</span></h1>
    <p>{bio}</p>
    <div class="actions"><a class="button" href="projects.html">View projects {arrow}</a>{socials}</div>
  </div>
  <img class="portrait" src="assets/quentin.webp" alt="Quentin overlooking a lake and mountains">
</section>
<section class="block"><div class="heading"><h2>Featured projects</h2>
<a href="projects.html">All projects {arrow}</a></div>{cards}</section>
<section class="block"><div class="heading"><h2>Currently working on</h2></div>
<div class="work-item"><div><h3>LibreTrace</h3><p>Developing an open-source intelligence platform for digital footprint analysis and evidence-based investigations.</p></div><small>In development</small></div>
<div class="work-item"><div><h3><a href="projects/ust-net.html">UST-NET {arrow}</a></h3><p>Transitioning toward a distributed, power-efficient infrastructure with Kubernetes and dedicated network storage.</p></div><small>Ongoing</small></div>
</section>
{latest}""", title="Home")

render("projects", "Personal projects in software engineering, infrastructure, cybersecurity, and open-source intelligence.", f"""
<h1>Projects</h1><p class="lead">Personal projects in software engineering, infrastructure, cybersecurity, and open-source intelligence.</p>
{cards.replace('h3>', 'h2>')}
<a class="button" href="https://github.com/quentu?tab=repositories">More on GitHub {external}</a>""")
render("blog", "Documenting what I’m working on, what I’m learning, and the technology I explore along the way.", f"""
<div class="heading"><h1>Blog</h1><a href="feed.xml">RSS feed {external}</a></div><p class="lead">Documenting what I’m working on, what I’m learning, and the technology I explore along the way.</p>
{''.join(entries).replace('h3>', 'h2>') or '<p>No posts yet.</p>'}""")
render("contact", "Get in touch with Quentin Ustoy.", f"""
<h1>Get in touch</h1><p class="lead">I'm open to professional opportunities, technical discussions, and collaborations. Feel free to connect with me on LinkedIn or explore my work on GitHub. For project-specific questions, contributions, or feedback, please use the relevant GitHub repository.</p>
<div class="actions"><a class="button" href="https://www.linkedin.com/in/quentu/">{linkedin} LinkedIn {external}</a>
<a href="https://github.com/quentu">{github} GitHub {external}</a></div>""")


# Generate discovery files alongside the checked-in HTML.
sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for url in sorted(set(urls)):
    ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
ET.ElementTree(sitemap).write("sitemap.xml", encoding="utf-8", xml_declaration=True)
rss = ET.Element("rss", version="2.0")
channel = ET.SubElement(rss, "channel")
for key, value in (("title", "Quentin Ustoy · Blog"), ("link", SITE + "blog.html"), ("description", "Project updates and technical writing.")):
    ET.SubElement(channel, key).text = value
for title, slug, day, intro, categories in feed_items:
    item = ET.SubElement(channel, "item")
    url = SITE + f"blog/{slug}.html"
    for key, value in (("title", title), ("link", url), ("guid", url), ("description", escape(intro)), ("pubDate", formatdate(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp(), usegmt=True))):
        ET.SubElement(item, key).text = value
    for category in categories:
        ET.SubElement(item, "category").text = category
ET.ElementTree(rss).write("feed.xml", encoding="utf-8", xml_declaration=True)
