"""Web : ouvrir des pages et faire des recherches."""
import urllib.parse
import webbrowser

from . import outil


@outil("Ouvre une page web dans le navigateur.",
       url=("string", "Adresse, par exemple « youtube.com » ou « https://… »"))
def ouvrir_url(url: str) -> str:
    if "://" not in url:
        url = "https://" + url
    webbrowser.open(url)
    return f"Page ouverte : {url}"


@outil("Fait une recherche sur Google ou YouTube dans le navigateur.",
       requete=("string", "Ce qu'il faut chercher"),
       site=("string", "« google » (par défaut) ou « youtube »"))
def recherche_web(requete: str, site: str = "google") -> str:
    q = urllib.parse.quote_plus(requete)
    if "youtube" in site.lower():
        url = f"https://www.youtube.com/results?search_query={q}"
    else:
        url = f"https://www.google.com/search?q={q}"
    webbrowser.open(url)
    return f"Recherche lancée : {requete}"
