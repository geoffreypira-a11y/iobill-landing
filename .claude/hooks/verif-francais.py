#!/usr/bin/env python3
# Garde-fou : à la fin de chaque réponse de Claude, vérifie que le dernier
# message est en français. S'il est en anglais, la fin du tour est bloquée et
# Claude doit le réécrire en français. Ne bloque jamais deux fois de suite.
import json, re, sys

try:
    entree = json.load(sys.stdin)
except Exception:
    sys.exit(0)
if entree.get("stop_hook_active"):
    sys.exit(0)  # déjà relancé par ce garde-fou : pas de boucle

texte = ""
try:
    with open(entree.get("transcript_path", ""), encoding="utf-8") as f:
        lignes = f.read().splitlines()
    for l in reversed(lignes[-400:]):
        try:
            o = json.loads(l)
        except Exception:
            continue
        if o.get("type") == "user" and isinstance(o.get("message", {}).get("content"), str):
            break  # début du tour : rien d'écrit par Claude depuis
        if o.get("type") != "assistant":
            continue
        morceaux = [c.get("text", "") for c in o.get("message", {}).get("content", []) if c.get("type") == "text"]
        if any(morceaux):
            texte = "\n".join(morceaux)
            break
except Exception:
    sys.exit(0)

# Ignore le code et les liens : seuls les mots comptent.
propre = re.sub(r"```.*?```|`[^`]*`|https?://\S+", " ", texte, flags=re.S).lower()
mots = re.findall(r"[a-zàâçéèêëîïôûùüÿœ']+", propre)
EN = {"the", "and", "you", "your", "is", "are", "to", "of", "it", "that", "this", "with", "for", "was", "were", "have", "has", "will", "would", "should", "shall", "can", "what", "which", "now", "done", "check", "still", "we", "i'll", "i've", "don't", "isn't", "it's"}
FR = {"le", "la", "les", "des", "et", "est", "tu", "ton", "ta", "tes", "je", "une", "un", "du", "pour", "dans", "sur", "pas", "que", "qui", "avec", "ce", "cette", "ça", "sont", "à", "au", "aux", "nous", "vous", "mon", "mes"}
en = sum(m in EN for m in mots)
fr = sum(m in FR for m in mots)
if en >= 6 and en > 2 * fr:
    print(json.dumps({
        "decision": "block",
        "reason": "Ton dernier message est en anglais. Réécris-le entièrement en français (réponse, conclusions et questions), sans rien changer d'autre.",
    }, ensure_ascii=False))
sys.exit(0)
