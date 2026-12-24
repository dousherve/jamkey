"""What jamkey's helper says, in English and in French.

English is in the code: say("Can't write in {folder}", folder=...). It's an ordinary string, so it can be kept,
compared and sent as it is. translate(answer, language) puts everything said in an answer in the reader's language,
just before it's sent: two people may read the same problem in two languages.
"""
import re

LANGUAGES = ("en", "fr")
# Ordinary spaces here: the ones French wants before ? ! : ; and inside « » are made non-breaking below.
FRENCH = {
    # Recording
    "The sound card was unplugged. The jam is saved up to there.": "La carte son a été débranchée. La jam est enregistrée jusque-là.",
    "The disk is almost full. The jam is saved up to there.": "Le disque est presque plein. La jam est enregistrée jusque-là.",
    "Ableton Live was closed, or stopped answering. The jam is saved up to there.": "Ableton Live a été fermé, ou ne répondait plus. La jam est enregistrée jusque-là.",
    "The recorder stopped unexpectedly. The jam is saved up to there.": "L'enregistrement s'est arrêté tout seul. La jam est enregistrée jusque-là.",
    "The mic is silent. Allow Ableton Live in System Settings > Privacy & Security > Microphone.": "Le micro ne capte rien. Autorise Ableton Live dans Réglages Système > Confidentialité et sécurité > Micro.",
    "Not enough free space on the disk to record": "Pas assez de place sur le disque pour enregistrer",
    "Couldn't write in {folder}": "Impossible d'écrire dans {folder}",
    "The sound card isn't answering": "La carte son ne répond pas",
    "Plug in a sound card to record, or choose a mic in jamkey's settings on the Mac": "Branche une carte son pour enregistrer, ou choisis un micro dans les réglages de jamkey sur le Mac",
    "Connect {card} to record, or choose another mic in jamkey's settings on the Mac": "Connecte {card} pour enregistrer, ou choisis un autre micro dans les réglages de jamkey sur le Mac",
    "The sound card couldn't be opened": "Impossible d'utiliser la carte son",
    # Folders
    "Where should jamkey save your jams?": "Où veux-tu enregistrer tes jams ?",
    "Where should jamkey keep the beats it downloads?": "Où veux-tu garder les prods téléchargées ?",
    "Where should jamkey make Ableton projects?": "Où veux-tu créer les projets Ableton ?",
    "Choose": "Choisir",
    "Couldn't ask for a folder": "Impossible de te demander le dossier",
    "Can't write in {folder}": "Impossible d'écrire dans {folder}",
    # The Jams page
    "This jam isn't there any more": "Cette jam n'est plus là",
    "This beat isn't in that jam": "Cette prod n'est pas dans cette jam",
    "This file isn't there any more": "Ce fichier n'est plus là",
    "There's nothing to hear there": "Il n'y a rien à écouter à cet endroit",
    "This jam is being recorded. Stop it first.": "Cette jam est en cours d'enregistrement. Arrête-la d'abord.",
    "Nothing was deleted: it couldn't go to the Trash. Some disks don't have one.": "Rien n'a été supprimé : impossible de mettre à la corbeille. Certains disques n'en ont pas.",
    "Nothing was deleted: the disk is too full for the copy that goes to the Trash.": "Rien n'a été supprimé : le disque est trop plein pour la copie qui va dans la corbeille.",
    "Nothing was deleted: the copy for the Trash couldn't be made. Details are in helper.log.": "Rien n'a été supprimé : impossible de faire la copie pour la corbeille. Les détails sont dans helper.log.",
    "Only a part of it was deleted. Try again to finish.": "Une partie seulement a été supprimée. Réessaie pour finir.",
    # Ableton projects
    "There's no template in Ableton's User Library > Templates": "Il n'y a pas de template dans User Library > Templates, dans Ableton",
    "The template “{name}” is gone. Choose another one in jamkey's settings.": "Le template « {name} » n'est plus là. Choisis-en un autre dans les réglages de jamkey.",
    "The beat couldn't be downloaded from YouTube. Try again in a moment.": "Impossible de télécharger la prod depuis YouTube. Réessaie dans un instant.",
    "Ableton couldn't open the project. It's in {folder}": "Ableton n'a pas pu ouvrir le projet. Il est dans {folder}",
    "Open it after the jam: the project is in {folder}": "À ouvrir après la jam : le projet est dans {folder}",
    # A beat and its project, straight from YouTube
    "Play this beat on YouTube first": "Lance d'abord cette prod sur YouTube",
    "Another project is being made. Try again in a moment.": "Un autre projet est en cours de création. Réessaie dans un instant.",
    "The disk is full. Make some room, then try again.": "Le disque est plein. Fais de la place, puis réessaie.",
    "The beat couldn't be read. Details are in helper.log.": "Impossible de lire la prod. Les détails sont dans helper.log.",
    # The phone page
    "Open YouTube in Chrome on the Mac first": "Ouvre d'abord YouTube dans Chrome sur le Mac",
    "Couldn't open port {port} for phones": "Impossible d'ouvrir le port {port} pour les téléphones",
    "No mic in Ableton. Is the sound card connected?": "Pas de micro dans Ableton. Carte son branchée ?",
    "YouTube has nothing up next": "YouTube n'a rien à suivre",
    "Another beat is playing now": "Une autre prod joue maintenant",
    "The search didn't work. Is the Mac online?": "La recherche n'a pas marché. Le Mac est bien connecté à Internet ?",
    "By {author}": "Par {author}",
    "Key: {key}": "Tonalité : {key}",
    "BPM: {bpm}": "BPM : {bpm}",
    "The video says {bpm} BPM, but that's not what jamkey hears": "La vidéo dit {bpm} BPM, mais ce n'est pas ce que jamkey entend",
    "From the jam of {jam}": "Jam : {jam}",
    "Made {date} by jamkey": "Créé par jamkey le {date}",
    "{note} Major": "{note} majeur",
    "{note} Minor": "{note} mineur",
}
# A value called {note} is a key's. In the code it's "G#" or "Bb"; people see G♯ and B♭, or Sol♯ and Si♭ in French.
NOTES = {"C": "Do", "D": "Ré", "E": "Mi", "F": "Fa", "G": "Sol", "A": "La", "B": "Si"}


class Text(str):
    """Something said: the English text, which remembers how to say it in another language."""

    def __new__(cls, words, values):
        text = super().__new__(cls, words.format(**{k: note(v, "en") if k == "note" else v for k, v in values.items()}))
        text.words, text.values = words, values
        return text

    def translated(self, language):
        if language != "fr" or self.words not in FRENCH:
            return str(self)
        values = {k: note(v, language) if k == "note" else str(v).replace(".", ",") if isinstance(v, float) else translate(v, language) for k, v in self.values.items()}  # 142,5 BPM
        return french(FRENCH[self.words]).format(**values)


def note(name, language):
    return (NOTES[name[0]] if language == "fr" else name[0]) + name[1:].replace("#", "♯").replace("b", "♭")


def say(words, **values):
    return Text(words, values)


def french(words):
    return re.sub(r" (?=[?!:;»])|(?<=«) ", "\u00a0", words)


def translate(answer, language):
    """The same answer (a text, or lists and dicts with texts in them), in this language."""
    if language == "en":
        return answer
    if isinstance(answer, Text):
        return answer.translated(language)
    if isinstance(answer, dict):
        return {k: translate(v, language) for k, v in answer.items()}
    if isinstance(answer, (list, tuple)):
        return [translate(v, language) for v in answer]
    return answer


def wanted(request):
    """The language a request asks for: {"lang": "fr"}. English without it."""
    return request["lang"] if isinstance(request, dict) and request.get("lang") in LANGUAGES else "en"


def recognize(text):
    """A text that was said in another process, and kept in a file in English."""
    for words in FRENCH:
        names = re.findall(r"\{(\w+)\}", words)
        if found := re.fullmatch(re.sub(r"\\\{\w+\\\}", "(.+)", re.escape(words)), text, re.S):
            return say(words, **dict(zip(names, found.groups())))
    return text
