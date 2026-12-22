"""
sedix_i18n.py - traductions de Sedix Macro : English, Français, Română, हिन्दी (hindi), العربية (arabe).

Utilisation : tr("texte anglais", nom=valeur) -> texte dans la langue choisie (l'anglais sert de clé ;
un texte sans traduction s'affiche tel quel).

Arabe : Tk 8.6 ne gère ni la liaison des lettres ni le sens de lecture de droite à gauche. display()
relie donc les lettres (formes de présentation Unicode, tirées de la base `unicodedata`) et remet le
texte dans l'ordre visuel. Hindi : la mise en forme est faite par Windows (police Nirmala UI).
"""

import re
import unicodedata

LANGS = [("en", "English"), ("fr", "Français"), ("ro", "Română"), ("hi", "हिन्दी"), ("ar", "العربية")]
CODES = [c for c, _ in LANGS]
_INDEX = {"fr": 0, "ro": 1, "hi": 2, "ar": 3}
_state = {"lang": "en"}

# Polices qui contiennent les caractères de la langue (Consolas n'a ni devanagari ni arabe)
FONT_FOR = {"hi": "Nirmala UI", "ar": "Arial"}


def set_language(code):
    _state["lang"] = code if code in CODES else "en"


def get_language():
    return _state["lang"]


def map_font(family):
    return FONT_FOR.get(_state["lang"], family) if family in ("Consolas", "Segoe UI") else family


def detect_language():
    """Langue du système (fr / ro / hi / ar), sinon anglais."""
    import locale
    import warnings
    code = ""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            code = (locale.getdefaultlocale()[0] or "").lower()
    except Exception:
        pass
    for c in ("fr", "ro", "hi", "ar"):
        if code.startswith(c):
            return c
    return "en"


def tr(text, **kw):
    lang = _state["lang"]
    out = text
    if lang != "en":
        entry = TR.get(text)
        if entry:
            out = entry[_INDEX[lang]]
    return out.format(**kw) if kw else out


# ------------------------------------ arabe : liaison + sens de lecture ------------------------------------
_RIGHT = set("اأإآؤةىدذرزوٱ")                       # se lient seulement à la lettre précédente
_DUAL = set(chr(c) for c in range(0x0628, 0x064B)) - _RIGHT - {"ء", "ة"}
_MARKS = set(chr(c) for c in range(0x064B, 0x0653)) | {"ٰ"}
_FORMS = {}                                          # (lettres de base) -> {forme: caractère de présentation}
for _cp in range(0xFE70, 0xFEFD):
    _dec = unicodedata.decomposition(chr(_cp))
    _tag, _, _rest = _dec.partition(" ")
    _tag = _tag.strip("<>")
    if _tag in ("isolated", "final", "initial", "medial") and _rest:
        _base = tuple(chr(int(x, 16)) for x in _rest.split())
        if " " not in _base:
            _FORMS.setdefault(_base, {})[_tag] = chr(_cp)
_ALEFS = set("اأإآ")
_MIRROR = str.maketrans("()[]<>«»", ")(][><»«")


def _kind(c):
    if c in _RIGHT:
        return "R"
    if c in _DUAL:
        return "D"
    if c in _MARKS:
        return "T"
    return "N"


def shape_arabic(s):
    """Remplace chaque lettre arabe par sa forme (isolée / initiale / médiane / finale)."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        k = _kind(c)
        if k not in "RD":
            out.append(c)
            i += 1
            continue
        j = i - 1
        while j >= 0 and _kind(s[j]) == "T":
            j -= 1
        prev_joins = j >= 0 and _kind(s[j]) == "D"
        m = i + 1
        while m < n and _kind(s[m]) == "T":
            m += 1
        if c == "ل" and m < n and s[m] in _ALEFS:             # ligature lam-alef
            forms = _FORMS.get(("ل", s[m]), {})
            out.append(forms.get("final" if prev_joins else "isolated", c + s[m]))
            i = m + 1
            continue
        nxt_joins = k == "D" and m < n and _kind(s[m]) in "DR"
        form = ("medial" if prev_joins and nxt_joins else "final" if prev_joins
                else "initial" if nxt_joins else "isolated")
        forms = _FORMS.get((c,), {})
        out.append(forms.get(form) or forms.get("isolated") or c)
        i += 1
    return "".join(out)


def _is_rtl(c):
    return "\u0600" <= c <= "\u06ff" or "\ufb50" <= c <= "\ufdff" or "\ufe70" <= c <= "\ufeff"


def _is_ltr(c):
    return c.isalnum() and not _is_rtl(c)


def bidi_visual(s):
    """Ordre visuel (gauche -> droite) d'un texte de base droite-à-gauche."""
    types = ["R" if _is_rtl(c) else "L" if _is_ltr(c) else "N" for c in s]
    for i, t in enumerate(types):                      # neutres : entre deux blocs latins ils restent latins
        if t == "N":
            a = next((types[k] for k in range(i - 1, -1, -1) if types[k] != "N"), "R")
            b = next((types[k] for k in range(i + 1, len(s)) if types[k] != "N"), "R")
            types[i] = "L" if a == "L" and b == "L" else "R"
    runs, cur, cur_t = [], "", None
    for c, t in zip(s, types):
        if t != cur_t and cur:
            runs.append((cur_t, cur))
            cur = ""
        cur_t, cur = t, cur + c
    if cur:
        runs.append((cur_t, cur))
    return "".join(r if t == "L" else r[::-1].translate(_MIRROR) for t, r in reversed(runs))


def display(text):
    """Texte prêt à être dessiné par Tk (arabe : lettres liées + ordre visuel ; sinon inchangé)."""
    if _state["lang"] != "ar" or not isinstance(text, str) or not any(_is_rtl(c) for c in text):
        return text
    if any("\ufb50" <= c <= "\ufdff" or "\ufe70" <= c <= "\ufeff" for c in text):
        return text                                   # déjà en formes de présentation = déjà prêt
    return "\n".join(bidi_visual(shape_arabic(line)) for line in text.split("\n"))


def native_label(name, code):
    """Nom d'une langue écrit dans sa propre langue, prêt à afficher quelle que soit la langue active."""
    return bidi_visual(shape_arabic(name)) if code == "ar" else name


# ---------------------------------------- traductions ----------------------------------------
# "texte anglais": (français, roumain, hindi, arabe)
TR = {
    # --- navigation / titres
    "Macros": ("Macros", "Macro-uri", "मैक्रो", "الماكرو"),
    "Recorder": ("Enregistreur", "Înregistrator", "रिकॉर्डर", "المسجّل"),
    "Combos": ("Combos", "Combo-uri", "कॉम्बो", "الكومبو"),
    "Mouse Jitter": ("Tremblement", "Tremur mouse", "माउस कंपन", "اهتزاز الماوس"),
    "Keybinds": ("Touches", "Taste", "कुंजियाँ", "المفاتيح"),
    "Tools": ("Outils", "Unelte", "टूल्स", "الأدوات"),
    "License": ("Licence", "Licență", "लाइसेंस", "الترخيص"),
    "Macro Control": ("Contrôle macros", "Control macro", "मैक्रो नियंत्रण", "التحكم بالماكرو"),
    "engine armed globally": ("moteur armé globalement", "motor armat global", "इंजन ग्लोबली सक्रिय", "المحرك مفعّل عالميًا"),
    "Ctrl+S quick save": ("Ctrl+S sauvegarde rapide", "Ctrl+S salvare rapidă", "Ctrl+S त्वरित सेव", "Ctrl+S حفظ سريع"),
    # --- barre du haut
    "Stay on Top: {state}": ("Dessus : {state}", "Deasupra: {state}", "ऊपर रखें: {state}", "فوق الكل: {state}"),
    "Frosted: {n}%": ("Verre : {n}%", "Sticlă: {n}%", "फ्रॉस्टेड: {n}%", "زجاج: {n}%"),
    "● {n} ARMED": ("● {n} ARMÉ", "● {n} ARMAT", "● {n} सक्रिय", "● {n} مفعّل"),
    "● LOCKED": ("● BLOQUÉ", "● BLOCAT", "● लॉक", "● مقفل"),
    "ON": ("ON", "ON", "चालू", "تشغيل"),
    "OFF": ("OFF", "OFF", "बंद", "إيقاف"),
    # --- page Macros
    "+ New": ("+ Nouveau", "+ Nou", "+ नया", "+ جديد"),
    "▶ Start All": ("▶ Tout démarrer", "▶ Pornește tot", "▶ सब शुरू", "▶ تشغيل الكل"),
    "■ Stop All": ("■ Tout arrêter", "■ Oprește tot", "■ सब रोकें", "■ إيقاف الكل"),
    "Duplicate": ("Dupliquer", "Duplică", "डुप्लिकेट", "نسخ"),
    "Delete": ("Supprimer", "Șterge", "हटाएँ", "حذف"),
    "Start": ("Démarrer", "Pornește", "शुरू", "تشغيل"),
    "Stop": ("Arrêter", "Oprește", "रोकें", "إيقاف"),
    "MACROS": ("MACROS", "MACRO-URI", "मैक्रो", "الماكرو"),
    "TRIGGER": ("DÉCLENCHEUR", "DECLANȘATOR", "ट्रिगर", "المشغّل"),
    "what starts this macro": ("ce qui lance cette macro", "ce pornește acest macro", "जो इस मैक्रो को शुरू करता है", "ما يبدأ هذا الماكرو"),
    "OUTPUT": ("SORTIE", "IEȘIRE", "आउटपुट", "المخرجات"),
    "what the macro performs": ("ce que fait la macro", "ce execută macro-ul", "मैक्रो क्या करता है", "ما ينفذه الماكرو"),
    "SPEED": ("VITESSE", "VITEZĂ", "गति", "السرعة"),
    "how fast the output repeats": ("vitesse de répétition de la sortie", "cât de repede se repetă ieșirea",
                                    "आउटपुट कितनी तेज़ दोहराया जाए", "سرعة تكرار المخرجات"),
    "Mode": ("Mode", "Mod", "मोड", "الوضع"),
    "Hold": ("Maintenir", "Ține", "होल्ड", "ضغط مستمر"),
    "Toggle": ("Basculer", "Comutare", "टॉगल", "تبديل"),
    "Min hold (ms)": ("Maintien (ms)", "Ținere (ms)", "होल्ड (ms)", "ضغط أدنى (ms)"),
    "0 = any tap  ·  Toggle: press once to start, again to stop": (
        "0 = tout appui · Basculer : appuie pour lancer/arrêter",
        "0 = orice atingere · Comutare: apasă pentru pornire/oprire",
        "0 = कोई भी टैप · टॉगल: एक बार शुरू, फिर रोकें",
        "0 = أي ضغطة · تبديل: اضغط للتشغيل والإيقاف"),
    "The output is tapped again and again at the speed set below.": (
        "La sortie est répétée à la vitesse réglée ci-dessous.", "Ieșirea se repetă la viteza setată mai jos.",
        "आउटपुट नीचे सेट गति पर बार-बार दबता है।", "تتكرر المخرجات بالسرعة المحددة أدناه."),
    "Start / Stop test the selected macro.": (
        "Démarrer / Arrêter teste la macro sélectionnée.", "Pornește / Oprește testează macro-ul selectat.",
        "शुरू / रोकें चुने हुए मैक्रो को टेस्ट करता है।", "تشغيل / إيقاف لاختبار الماكرو المحدد."),
    "Fires only while armed and Sedix is not focused.": (
        "Agit seulement armée, quand Sedix n'a pas le focus.", "Acționează doar când e armat și Sedix nu e activ.",
        "केवल तब चलता है जब सक्रिय हो और Sedix फ़ोकस में न हो।", "تعمل فقط عند التفعيل وعدم تركيز Sedix."),
    "{n} presses/sec": ("{n} appuis/s", "{n} apăsări/s", "{n} प्रेस/से", "{n} ضغطة/ث"),
    "Keyboard": ("Clavier", "Tastatură", "कीबोर्ड", "لوحة المفاتيح"),
    "Mouse": ("Souris", "Mouse", "माउस", "الماوس"),
    "Key": ("Touche", "Tastă", "कुंजी", "مفتاح"),
    "Left": ("Gauche", "Stânga", "बायाँ", "يسار"),
    "Right": ("Droit", "Dreapta", "दायाँ", "يمين"),
    "Middle": ("Milieu", "Mijloc", "बीच का", "وسط"),
    "Button 4": ("Bouton 4", "Buton 4", "बटन 4", "زر 4"),
    "Button 5": ("Bouton 5", "Buton 5", "बटन 5", "زر 5"),
    "press a key…": ("appuie sur une touche…", "apasă o tastă…", "कुंजी दबाएँ…", "اضغط مفتاحًا…"),
    "✎ Capture": ("✎ Capturer", "✎ Captură", "✎ कैप्चर", "✎ التقاط"),
    # --- Recorder
    "RECORDER": ("ENREGISTREUR", "ÎNREGISTRATOR", "रिकॉर्डर", "المسجّل"),
    "Record your keys and left clicks with their timings, replay them or save them as a combo.": (
        "Enregistre tes touches et clics gauches avec leur timing, rejoue-les ou sauve-les en combo.",
        "Înregistrează tastele și clicurile stânga cu timpii lor, redă-le sau salvează-le ca combo.",
        "अपनी कुंजियाँ और बायाँ क्लिक समय के साथ रिकॉर्ड करें, दोबारा चलाएँ या कॉम्बो में सेव करें।",
        "سجّل مفاتيحك ونقرات اليسار مع توقيتها، أعد تشغيلها أو احفظها ككومبو."),
    "PLAY  ▶": ("LIRE  ▶", "REDĂ  ▶", "चलाएँ  ▶", "تشغيل  ▶"),
    "CLEAR": ("EFFACER", "ȘTERGE", "साफ़ करें", "مسح"),
    "Name": ("Nom", "Nume", "नाम", "الاسم"),
    "SAVE AS COMBO": ("SAUVER EN COMBO", "SALVEAZĂ CA COMBO", "कॉम्बो में सेव", "حفظ ككومبو"),
    "EVENTS": ("ÉVÈNEMENTS", "EVENIMENTE", "इवेंट", "الأحداث"),
    "● RECORD": ("● ENREGISTRER", "● ÎNREGISTREAZĂ", "● रिकॉर्ड", "● تسجيل"),
    "■ STOP REC": ("■ ARRÊTER ENREG.", "■ OPREȘTE ÎNREG.", "■ रिकॉर्ड रोकें", "■ إيقاف التسجيل"),
    "Idle": ("Inactif", "Inactiv", "निष्क्रिय", "خامل"),
    "{status}  ·  {n} events": ("{status}  ·  {n} évènements", "{status}  ·  {n} evenimente",
                                "{status}  ·  {n} इवेंट", "{status}  ·  {n} حدث"),
    # --- Combos
    "COMBOS": ("COMBOS", "COMBO-URI", "कॉम्बो", "الكومبو"),
    "IMPORT  .json .txt .tgm .ahk": ("IMPORTER  .json .txt .tgm .ahk", "IMPORT  .json .txt .tgm .ahk",
                                     "इम्पोर्ट  .json .txt .tgm .ahk", "استيراد  .json .txt .tgm .ahk"),
    "RELOAD  ({key})": ("RECHARGER  ({key})", "REÎNCARCĂ  ({key})", "रीलोड  ({key})", "إعادة تحميل  ({key})"),
    "RUN  ▶  ({key})": ("LANCER  ▶  ({key})", "RULEAZĂ  ▶  ({key})", "चलाएँ  ▶  ({key})", "تنفيذ  ▶  ({key})"),
    "STOP  ■  ({key})": ("ARRÊT  ■  ({key})", "STOP  ■  ({key})", "स्टॉप  ■  ({key})", "إيقاف  ■  ({key})"),
    "LOOP : {state}  ({key})": ("BOUCLE : {state}  ({key})", "BUCLĂ : {state}  ({key})",
                                "लूप : {state}  ({key})", "تكرار : {state}  ({key})"),
    "{key} : next combo": ("{key} : combo suivant", "{key} : combo următor", "{key} : अगला कॉम्बो", "{key} : الكومبو التالي"),
    "Buttons act immediately (keys go to the active window).": (
        "Les boutons agissent tout de suite (touches vers la fenêtre active).",
        "Butoanele acționează imediat (tastele merg în fereastra activă).",
        "बटन तुरंत काम करते हैं (कुंजियाँ सक्रिय विंडो में जाती हैं)।",
        "الأزرار تعمل فورًا (المفاتيح تذهب للنافذة النشطة)."),
    "Buttons start after {n} s : switch to Roblox.": (
        "Les boutons démarrent après {n} s : passe sur Roblox.", "Butoanele pornesc după {n} s : treci în Roblox.",
        "बटन {n} सेकंड बाद शुरू होते हैं : Roblox पर जाएँ।", "تبدأ الأزرار بعد {n} ث : انتقل إلى Roblox."),
    "Files: macros/ (.json .txt .tgm .ahk)": ("Fichiers : macros/ (.json .txt .tgm .ahk)", "Fișiere: macros/ (.json .txt .tgm .ahk)",
                                              "फ़ाइलें: macros/ (.json .txt .tgm .ahk)", "الملفات: macros/ (.json .txt .tgm .ahk)"),
    "RELOAD": ("RECHARGER", "REÎNCARCĂ", "रीलोड", "إعادة تحميل"),
    "RUN  ▶": ("LANCER  ▶", "RULEAZĂ  ▶", "चलाएँ  ▶", "تنفيذ  ▶"),
    "STOP  ■": ("ARRÊT  ■", "STOP  ■", "स्टॉप  ■", "إيقاف  ■"),
    # --- Mouse Jitter
    "MOUSE JITTER": ("TREMBLEMENT SOURIS", "TREMUR MOUSE", "माउस कंपन", "اهتزاز الماوس"),
    "Shakes the cursor by a few pixels while the trigger is held (or toggled).": (
        "Secoue le curseur de quelques pixels tant que le déclencheur est tenu (ou activé).",
        "Zgudui cursorul cu câțiva pixeli cât timp declanșatorul e ținut (sau activat).",
        "ट्रिगर दबाए रखने (या टॉगल) पर कर्सर को कुछ पिक्सल हिलाता है।",
        "يهز المؤشر ببضع بكسلات أثناء الضغط على المشغّل (أو تفعيله)."),
    "JITTER : {state}": ("TREMBLEMENT : {state}", "TREMUR : {state}", "कंपन : {state}", "اهتزاز : {state}"),
    "Amplitude (px)": ("Amplitude (px)", "Amplitudine (px)", "आयाम (px)", "السعة (px)"),
    "Interval (ms)": ("Intervalle (ms)", "Interval (ms)", "अंतराल (ms)", "الفاصل (ms)"),
    "How it works": ("Fonctionnement", "Cum funcționează", "यह कैसे काम करता है", "كيف يعمل"),
    "Each step moves the mouse by a random offset in [-amplitude, +amplitude]": (
        "Chaque pas déplace la souris d'un décalage aléatoire dans [-amplitude, +amplitude]",
        "Fiecare pas mută mouse-ul cu un decalaj aleatoriu în [-amplitudine, +amplitudine]",
        "हर कदम माउस को [-आयाम, +आयाम] में किसी यादृच्छिक दूरी पर ले जाता है",
        "كل خطوة تحرك الماوس بإزاحة عشوائية ضمن [-السعة، +السعة]"),
    "then moves it back, so the cursor never drifts away.": (
        "puis le ramène, le curseur ne dérive donc jamais.", "apoi îl aduce înapoi, deci cursorul nu se îndepărtează.",
        "फिर वापस लाता है, इसलिए कर्सर कभी भटकता नहीं।", "ثم يعيده، فلا ينحرف المؤشر أبدًا."),
    "Arm it with the switch above; it only fires while Sedix is not focused.": (
        "Active-le avec l'interrupteur ci-dessus ; il n'agit que si Sedix n'a pas le focus.",
        "Armează-l cu comutatorul de sus; acționează doar când Sedix nu e activ.",
        "ऊपर के स्विच से सक्रिय करें; यह तभी चलता है जब Sedix फ़ोकस में न हो।",
        "فعّله بالمفتاح أعلاه؛ يعمل فقط عندما لا يكون Sedix في التركيز."),
    "Stop everything at any time with the STOP hotkey (Keybinds page).": (
        "Arrête tout à tout moment avec le raccourci STOP (page Touches).", "Oprește tot oricând cu tasta rapidă STOP (pagina Taste).",
        "STOP हॉटकी (कुंजियाँ पेज) से कभी भी सब रोकें।", "أوقف كل شيء في أي وقت بمفتاح STOP (صفحة المفاتيح)."),
    # --- Keybinds
    "HOTKEYS": ("RACCOURCIS", "TASTE RAPIDE", "हॉटकी", "الاختصارات"),
    "global shortcuts : work while Roblox is focused": (
        "raccourcis globaux : actifs même dans Roblox", "scurtături globale : funcționează și în Roblox",
        "ग्लोबल शॉर्टकट : Roblox में भी काम करते हैं", "اختصارات عامة : تعمل أثناء Roblox"),
    "RESET HOTKEYS": ("RÉINITIALISER RACCOURCIS", "RESETEAZĂ TASTELE", "हॉटकी रीसेट", "إعادة ضبط الاختصارات"),
    "Letters, digits, F1-F20, arrows,": ("Lettres, chiffres, F1-F20, flèches,", "Litere, cifre, F1-F20, săgeți,",
                                         "अक्षर, अंक, F1-F20, तीर,", "أحرف، أرقام، F1-F20، أسهم،"),
    "space, shift, ctrl, alt, enter, tab.": ("espace, maj, ctrl, alt, entrée, tab.", "spațiu, shift, ctrl, alt, enter, tab.",
                                             "स्पेस, शिफ्ट, ctrl, alt, एंटर, टैब।", "مسافة، shift، ctrl، alt، enter، tab."),
    "A key already in use is swapped.": ("Une touche déjà utilisée est échangée.", "O tastă deja folosită este schimbată.",
                                         "पहले से उपयोग हो रही कुंजी की अदला-बदली होती है।", "المفتاح المستخدم يتم تبديله."),
    "GAME KEYS": ("TOUCHES DE JEU", "TASTE JOC", "गेम कुंजियाँ", "مفاتيح اللعبة"),
    "your Roblox keybinds : combos and builds": ("tes touches Roblox : combos et builds", "tastele tale Roblox : combo-uri și build-uri",
                                                 "आपकी Roblox कुंजियाँ : कॉम्बो और बिल्ड", "مفاتيح Roblox لديك : الكومبو والبنى"),
    "use Z X C V F and slots 1-6 and adapt to them": (
        "utilisent Z X C V F et les emplacements 1-6 et s'y adaptent", "folosesc Z X C V F și sloturile 1-6 și se adaptează",
        "Z X C V F और स्लॉट 1-6 उपयोग होते हैं और उनके अनुसार ढलते हैं", "تستخدم Z X C V F والخانات 1-6 وتتكيف معها"),
    "RESET GAME KEYS": ("RÉINITIALISER TOUCHES JEU", "RESETEAZĂ TASTE JOC", "गेम कुंजियाँ रीसेट", "إعادة ضبط مفاتيح اللعبة"),
    "Move {k}": ("Coup {k}", "Mișcare {k}", "मूव {k}", "حركة {k}"),
    "Slot {n}": ("Case {n}", "Slot {n}", "स्लॉट {n}", "خانة {n}"),
    "Loop combo": ("Boucle combo", "Buclă combo", "कॉम्बो लूप", "تكرار الكومبو"),
    "Run combo once": ("Combo une fois", "Combo o dată", "कॉम्बो एक बार", "كومبو مرة واحدة"),
    "Next combo": ("Combo suivant", "Combo următor", "अगला कॉम्बो", "الكومبو التالي"),
    "Spam M1": ("Spam M1", "Spam M1", "M1 स्पैम", "سبام M1"),
    "Reload combos": ("Recharger combos", "Reîncarcă combo", "कॉम्बो रीलोड", "إعادة تحميل"),
    "Record on / off": ("Enreg. on / off", "Înreg. on / off", "रिकॉर्ड चालू / बंद", "تسجيل تشغيل / إيقاف"),
    "STOP everything": ("TOUT ARRÊTER", "OPREȘTE TOT", "सब रोकें", "إيقاف الكل"),
    "Toggle overlay": ("Afficher overlay", "Arată overlay", "ओवरले दिखाएँ", "إظهار/إخفاء"),
    "Window size": ("Taille fenêtre", "Mărime fereastră", "विंडो आकार", "حجم النافذة"),
    # --- License
    "LICENSE": ("LICENCE", "LICENȚĂ", "लाइसेंस", "الترخيص"),
    "Tier": ("Niveau", "Nivel", "स्तर", "المستوى"),
    "Expires": ("Expire", "Expiră", "समाप्ति", "ينتهي"),
    "Key ID": ("ID clé", "ID cheie", "की ID", "معرّف المفتاح"),
    "Machine ID": ("ID machine", "ID mașină", "मशीन ID", "معرّف الجهاز"),
    "COPY": ("COPIER", "COPIAZĂ", "कॉपी", "نسخ"),
    "Send your Machine ID to the seller if your key must be tied to this PC.": (
        "Envoie ton ID machine au vendeur si ta clé doit être liée à ce PC.",
        "Trimite ID-ul mașinii vânzătorului dacă cheia trebuie legată de acest PC.",
        "यदि कुंजी इस PC से जुड़ी होनी चाहिए तो अपना मशीन ID विक्रेता को भेजें।",
        "أرسل معرّف جهازك للبائع إذا كان المفتاح مرتبطًا بهذا الجهاز."),
    "ACTIVATE": ("ACTIVER", "ACTIVEAZĂ", "सक्रिय करें", "تفعيل"),
    "Paste your key, or load the key file you received.": (
        "Colle ta clé, ou charge le fichier de clé reçu.", "Lipește cheia sau încarcă fișierul primit.",
        "अपनी कुंजी पेस्ट करें या मिली हुई कुंजी फ़ाइल लोड करें।", "الصق مفتاحك أو حمّل ملف المفتاح الذي استلمته."),
    "PASTE KEY": ("COLLER LA CLÉ", "LIPEȘTE CHEIA", "कुंजी पेस्ट", "لصق المفتاح"),
    "LOAD KEY FILE": ("CHARGER FICHIER", "ÎNCARCĂ FIȘIER", "फ़ाइल लोड", "تحميل ملف"),
    "REMOVE KEY": ("RETIRER LA CLÉ", "ȘTERGE CHEIA", "कुंजी हटाएँ", "حذف المفتاح"),
    "Keys are signed : they cannot be forged or edited.": (
        "Les clés sont signées : impossible de les falsifier.", "Cheile sunt semnate : nu pot fi falsificate.",
        "कुंजियाँ हस्ताक्षरित हैं : उन्हें नकली या संपादित नहीं किया जा सकता।", "المفاتيح موقّعة : لا يمكن تزويرها أو تعديلها."),
    "An expired key locks the app again automatically.": (
        "Une clé expirée reverrouille l'appli automatiquement.", "O cheie expirată blochează din nou aplicația automat.",
        "समाप्त कुंजी ऐप को अपने आप फिर लॉक कर देती है।", "المفتاح المنتهي يقفل التطبيق تلقائيًا."),
    "Locked : macros, combos, recorder playback and hotkey actions do nothing.": (
        "Verrouillé : macros, combos, lecture et raccourcis sont inactifs.", "Blocat : macro-uri, combo-uri, redare și scurtături sunt inactive.",
        "लॉक : मैक्रो, कॉम्बो, रिकॉर्डर प्लेबैक और हॉटकी काम नहीं करते।", "مقفل : الماكرو والكومبو وإعادة التسجيل والاختصارات لا تعمل."),
    "● LICENSE SYSTEM OFF": ("● SYSTÈME DE LICENCE INACTIF", "● SISTEM DE LICENȚĂ INACTIV", "● लाइसेंस सिस्टम बंद", "● نظام الترخيص متوقف"),
    "● LICENSED · {tier}": ("● LICENCIÉ · {tier}", "● LICENȚIAT · {tier}", "● लाइसेंस प्राप्त · {tier}", "● مرخّص · {tier}"),
    "LICENSED  ·  {tier}": ("LICENCIÉ  ·  {tier}", "LICENȚIAT  ·  {tier}", "लाइसेंस  ·  {tier}", "مرخّص  ·  {tier}"),
    "LOCKED": ("BLOQUÉ", "BLOCAT", "लॉक", "مقفل"),
    "Reason : {reason}": ("Raison : {reason}", "Motiv : {reason}", "कारण : {reason}", "السبب : {reason}"),
    "No public key found in assets/ : the app runs unlocked (see LISEZMOI-licences.md).": (
        "Aucune clé publique dans assets/ : l'appli fonctionne librement (voir LISEZMOI-licences.md).",
        "Nicio cheie publică în assets/ : aplicația rulează liber (vezi LISEZMOI-licences.md).",
        "assets/ में कोई सार्वजनिक कुंजी नहीं : ऐप खुला चलता है (LISEZMOI-licences.md देखें)।",
        "لا يوجد مفتاح عام في assets/ : التطبيق يعمل بحرية (انظر LISEZMOI-licences.md)."),
    "Lifetime": ("À vie", "Pe viață", "आजीवन", "مدى الحياة"),
    "{date}  ({n} days left)": ("{date}  ({n} jours restants)", "{date}  ({n} zile rămase)", "{date}  ({n} दिन शेष)", "{date}  (متبقي {n} يوم)"),
    "bound to this PC": ("lié à ce PC", "legat de acest PC", "इस PC से जुड़ा", "مرتبط بهذا الجهاز"),
    "License system is off : nothing to activate.": (
        "Système de licence inactif : rien à activer.", "Sistemul de licență e inactiv : nimic de activat.",
        "लाइसेंस सिस्टम बंद है : सक्रिय करने को कुछ नहीं।", "نظام الترخيص متوقف : لا شيء للتفعيل."),
    "Paste a key first.": ("Colle d'abord une clé.", "Lipește mai întâi o cheie.", "पहले कुंजी पेस्ट करें।", "الصق مفتاحًا أولًا."),
    "Key refused : {reason}": ("Clé refusée : {reason}", "Cheie respinsă : {reason}", "कुंजी अस्वीकृत : {reason}", "تم رفض المفتاح : {reason}"),
    "Cannot save the key : {err}": ("Impossible d'enregistrer la clé : {err}", "Nu pot salva cheia : {err}",
                                    "कुंजी सेव नहीं हो सकी : {err}", "تعذّر حفظ المفتاح : {err}"),
    "Key accepted. Welcome !": ("Clé acceptée. Bienvenue !", "Cheie acceptată. Bun venit !", "कुंजी स्वीकृत। स्वागत है !", "تم قبول المفتاح. مرحبًا !"),
    "The clipboard is empty.": ("Le presse-papiers est vide.", "Clipboard-ul este gol.", "क्लिपबोर्ड खाली है।", "الحافظة فارغة."),
    "Cannot read this file : {err}": ("Impossible de lire ce fichier : {err}", "Nu pot citi fișierul : {err}",
                                      "यह फ़ाइल पढ़ी नहीं जा सकी : {err}", "تعذّرت قراءة هذا الملف : {err}"),
    "Key removed.": ("Clé retirée.", "Cheie ștearsă.", "कुंजी हटा दी गई।", "تمت إزالة المفتاح."),
    "Machine ID copied to the clipboard.": ("ID machine copié dans le presse-papiers.", "ID mașină copiat în clipboard.",
                                            "मशीन ID क्लिपबोर्ड में कॉपी हुआ।", "تم نسخ معرّف الجهاز إلى الحافظة."),
    # raisons de refus d'une clé
    "unknown key format (it must start with SDX1-)": (
        "format de clé inconnu (elle doit commencer par SDX1-)", "format de cheie necunoscut (trebuie să înceapă cu SDX1-)",
        "अज्ञात कुंजी प्रारूप (SDX1- से शुरू होना चाहिए)", "تنسيق مفتاح غير معروف (يجب أن يبدأ بـ SDX1-)"),
    "unreadable key (missing characters ?)": ("clé illisible (caractères manquants ?)", "cheie ilizibilă (caractere lipsă ?)",
                                              "कुंजी पढ़ी नहीं जा सकती (अक्षर छूटे ?)", "مفتاح غير مقروء (أحرف ناقصة ؟)"),
    "key too short (copied entirely ?)": ("clé trop courte (copiée en entier ?)", "cheie prea scurtă (copiată complet ?)",
                                          "कुंजी बहुत छोटी (पूरी कॉपी की ?)", "المفتاح قصير جدًا (نُسخ كاملًا ؟)"),
    "invalid signature : the key is wrong or was modified": (
        "signature invalide : clé fausse ou modifiée", "semnătură invalidă : cheie greșită sau modificată",
        "अमान्य हस्ताक्षर : कुंजी गलत या बदली गई", "توقيع غير صالح : المفتاح خاطئ أو معدّل"),
    "unsupported key version : update the app": (
        "version de clé non supportée : mets l'appli à jour", "versiune de cheie nesuportată : actualizează aplicația",
        "असमर्थित कुंजी संस्करण : ऐप अपडेट करें", "إصدار مفتاح غير مدعوم : حدّث التطبيق"),
    "key revoked": ("clé révoquée", "cheie revocată", "कुंजी रद्द की गई", "تم إلغاء المفتاح"),
    "key expired on {date}": ("clé expirée le {date}", "cheie expirată la {date}", "कुंजी {date} को समाप्त हुई", "انتهى المفتاح في {date}"),
    "key tied to another PC": ("clé liée à un autre PC", "cheie legată de alt PC", "कुंजी किसी अन्य PC से जुड़ी है", "المفتاح مرتبط بجهاز آخر"),
    "no key saved": ("aucune clé enregistrée", "nicio cheie salvată", "कोई कुंजी सेव नहीं", "لا يوجد مفتاح محفوظ"),
    # --- Tools
    "SETTINGS": ("PARAMÈTRES", "SETĂRI", "सेटिंग्स", "الإعدادات"),
    "STAY ON TOP : {state}": ("AU-DESSUS : {state}", "DEASUPRA : {state}", "हमेशा ऊपर : {state}", "دائمًا فوق : {state}"),
    "SAVE CONFIG  (Ctrl+S)": ("SAUVER CONFIG  (Ctrl+S)", "SALVEAZĂ CONFIG  (Ctrl+S)", "कॉन्फ़िग सेव  (Ctrl+S)", "حفظ الإعدادات  (Ctrl+S)"),
    "Frosted glass": ("Verre dépoli", "Sticlă mată", "फ्रॉस्टेड ग्लास", "زجاج مصنفر"),
    "Start delay": ("Délai de départ", "Întârziere start", "शुरू में देरी", "تأخير البدء"),
    "Opacity": ("Opacité", "Opacitate", "पारदर्शिता", "العتامة"),
    "Window": ("Fenêtre", "Fereastră", "विंडो", "النافذة"),
    "NORMAL": ("NORMAL", "NORMAL", "सामान्य", "عادي"),
    "SEMI-FULL": ("SEMI-PLEIN", "SEMI-COMPLET", "अर्ध-पूर्ण", "شبه كامل"),
    "FULLSCREEN": ("PLEIN ÉCRAN", "ECRAN COMPLET", "फ़ुल स्क्रीन", "ملء الشاشة"),
    "OPEN CONFIG FOLDER": ("OUVRIR DOSSIER CONFIG", "DESCHIDE DOSAR CONFIG", "कॉन्फ़िग फ़ोल्डर खोलें", "فتح مجلد الإعدادات"),
    "OPEN MACROS FOLDER": ("OUVRIR DOSSIER MACROS", "DESCHIDE DOSAR MACRO", "मैक्रो फ़ोल्डर खोलें", "فتح مجلد الماكرو"),
    "JOURNAL": ("JOURNAL", "JURNAL", "लॉग", "السجل"),
    "none": ("aucun", "niciunul", "कोई नहीं", "بدون"),
    "Config : {path}": ("Config : {path}", "Config : {path}", "कॉन्फ़िग : {path}", "الإعدادات : {path}"),
    # --- messages du journal
    "[import] {stem}.ahk : truncated to {n} steps": (
        "[import] {stem}.ahk : tronqué à {n} étapes", "[import] {stem}.ahk : trunchiat la {n} pași",
        "[import] {stem}.ahk : {n} चरणों तक काटा गया", "[import] {stem}.ahk : تم الاقتطاع إلى {n} خطوة"),
    "[import] {stem}.ahk : {n} unsupported AutoHotkey line(s)/element(s) ignored": (
        "[import] {stem}.ahk : {n} ligne(s)/élément(s) AutoHotkey non supporté(s), ignoré(s)",
        "[import] {stem}.ahk : {n} linie/elemente AutoHotkey nesuportate, ignorate",
        "[import] {stem}.ahk : {n} असमर्थित AutoHotkey पंक्तियाँ/तत्व छोड़े गए",
        "[import] {stem}.ahk : تم تجاهل {n} سطر/عنصر AutoHotkey غير مدعوم"),
    "[import] {name} ignored -> {err}": ("[import] {name} ignoré -> {err}", "[import] {name} ignorat -> {err}",
                                         "[import] {name} छोड़ा गया -> {err}", "[import] {name} تم تجاهله -> {err}"),
    "[import] {name} : {n} macro(s)": ("[import] {name} : {n} macro(s)", "[import] {name} : {n} macro-uri",
                                       "[import] {name} : {n} मैक्रो", "[import] {name} : {n} ماكرو"),
    "License required : enter your key in the License page": (
        "Licence requise : entre ta clé dans la page Licence", "Licență necesară : introdu cheia în pagina Licență",
        "लाइसेंस आवश्यक : लाइसेंस पेज में अपनी कुंजी डालें", "الترخيص مطلوب : أدخل مفتاحك في صفحة الترخيص"),
    "Public key unreadable : {err}": ("Clé publique illisible : {err}", "Cheia publică nu poate fi citită : {err}",
                                      "सार्वजनिक कुंजी पढ़ी नहीं गई : {err}", "تعذّرت قراءة المفتاح العام : {err}"),
    "License system disabled (no public key in assets/)": (
        "Système de licence désactivé (aucune clé publique dans assets/)", "Sistem de licență dezactivat (nicio cheie publică în assets/)",
        "लाइसेंस सिस्टम बंद (assets/ में कोई सार्वजनिक कुंजी नहीं)", "نظام الترخيص معطّل (لا مفتاح عام في assets/)"),
    "License valid": ("Licence valide", "Licență validă", "लाइसेंस मान्य", "الترخيص صالح"),
    "License required : {reason}": ("Licence requise : {reason}", "Licență necesară : {reason}", "लाइसेंस आवश्यक : {reason}", "الترخيص مطلوب : {reason}"),
    "{key} was already used : the two hotkeys are swapped": (
        "{key} était déjà pris : les deux raccourcis sont échangés", "{key} era deja folosită : cele două taste sunt schimbate",
        "{key} पहले से उपयोग में था : दोनों हॉटकी बदल दी गईं", "{key} مستخدم مسبقًا : تم تبديل الاختصارين"),
    "{n} combo(s) available": ("{n} combo(s) disponible(s)", "{n} combo-uri disponibile", "{n} कॉम्बो उपलब्ध", "{n} كومبو متاح"),
    "Configuration saved : {path}": ("Configuration enregistrée : {path}", "Configurație salvată : {path}",
                                     "कॉन्फ़िगरेशन सेव हुआ : {path}", "تم حفظ الإعدادات : {path}"),
    "Cannot save ({path}) : {err}": ("Sauvegarde impossible ({path}) : {err}", "Nu pot salva ({path}) : {err}",
                                     "सेव नहीं हो सका ({path}) : {err}", "تعذّر الحفظ ({path}) : {err}"),
    "Configuration unreadable ({err}) : backup copy {name}": (
        "Configuration illisible ({err}) : copie de sécurité {name}", "Configurație ilizibilă ({err}) : copie de siguranță {name}",
        "कॉन्फ़िगरेशन पढ़ा नहीं गया ({err}) : बैकअप प्रति {name}", "الإعدادات غير مقروءة ({err}) : نسخة احتياطية {name}"),
    "Configuration unreadable ({err})": ("Configuration illisible ({err})", "Configurație ilizibilă ({err})",
                                         "कॉन्फ़िगरेशन पढ़ा नहीं गया ({err})", "الإعدادات غير مقروءة ({err})"),
    "Macro {i} ignored : {err}": ("Macro {i} ignorée : {err}", "Macro {i} ignorat : {err}", "मैक्रो {i} छोड़ा गया : {err}", "تم تجاهل الماكرو {i} : {err}"),
    "No configuration found : default values ({path})": (
        "Aucune configuration trouvée : valeurs par défaut ({path})", "Nicio configurație găsită : valori implicite ({path})",
        "कोई कॉन्फ़िगरेशन नहीं मिला : डिफ़ॉल्ट मान ({path})", "لم يتم العثور على إعدادات : قيم افتراضية ({path})"),
    "Old configuration imported from {path}": ("Ancienne configuration reprise depuis {path}", "Configurație veche preluată din {path}",
                                               "पुराना कॉन्फ़िगरेशन {path} से लिया गया", "تم استيراد إعدادات قديمة من {path}"),
    "Configuration loaded : {n} macro(s) · {path}": ("Configuration chargée : {n} macro(s) · {path}", "Configurație încărcată : {n} macro-uri · {path}",
                                                     "कॉन्फ़िगरेशन लोड : {n} मैक्रो · {path}", "تم تحميل الإعدادات : {n} ماكرو · {path}"),
    "Cannot open the folder : {err}": ("Impossible d'ouvrir le dossier : {err}", "Nu pot deschide dosarul : {err}",
                                       "फ़ोल्डर खोला नहीं जा सका : {err}", "تعذّر فتح المجلد : {err}"),
    "STOP : loop, M1 spam and macros stopped": ("STOP : boucle, spam M1 et macros arrêtés", "STOP : bucla, spam-ul M1 și macro-urile oprite",
                                                "STOP : लूप, M1 स्पैम और मैक्रो रुके", "إيقاف : تم إيقاف التكرار وسبام M1 والماكرو"),
    "Loop : {state}": ("Boucle : {state}", "Buclă : {state}", "लूप : {state}", "التكرار : {state}"),
    "M1 spam : {state}": ("Spam M1 : {state}", "Spam M1 : {state}", "M1 स्पैम : {state}", "سبام M1 : {state}"),
    "Active combo : {name}": ("Combo actif : {name}", "Combo activ : {name}", "सक्रिय कॉम्बो : {name}", "الكومبو النشط : {name}"),
    "Unsupported key (letters, digits, F1-F20, arrows, space, shift, ctrl, alt...)": (
        "Touche non supportée (lettres, chiffres, F1-F20, flèches, espace, shift, ctrl, alt...)",
        "Tastă nesuportată (litere, cifre, F1-F20, săgeți, spațiu, shift, ctrl, alt...)",
        "असमर्थित कुंजी (अक्षर, अंक, F1-F20, तीर, स्पेस, shift, ctrl, alt...)",
        "مفتاح غير مدعوم (أحرف، أرقام، F1-F20، أسهم، مسافة، shift، ctrl، alt...)"),
    "Background ignored ({name}) : {err}": ("Fond ignoré ({name}) : {err}", "Fundal ignorat ({name}) : {err}",
                                            "बैकग्राउंड छोड़ा गया ({name}) : {err}", "تم تجاهل الخلفية ({name}) : {err}"),
    "Fallback background unreadable : {err}": ("Fond de secours illisible : {err}", "Fundal de rezervă ilizibil : {err}",
                                               "बैकअप बैकग्राउंड पढ़ा नहीं गया : {err}", "الخلفية الاحتياطية غير مقروءة : {err}"),
    "Keyboard only for this key": ("Clavier uniquement pour cette touche", "Doar tastatură pentru această tastă",
                                   "इस कुंजी के लिए केवल कीबोर्ड", "لوحة المفاتيح فقط لهذا المفتاح"),
    "Pillow is required to enlarge the window : pip install pillow": (
        "Pillow est nécessaire pour agrandir la fenêtre : pip install pillow", "Pillow este necesar pentru mărirea ferestrei : pip install pillow",
        "विंडो बड़ी करने के लिए Pillow चाहिए : pip install pillow", "يلزم Pillow لتكبير النافذة : pip install pillow"),
    "Window : normal size": ("Fenêtre : taille normale", "Fereastră : mărime normală", "विंडो : सामान्य आकार", "النافذة : الحجم العادي"),
    "Window : semi fullscreen": ("Fenêtre : semi plein écran", "Fereastră : semi ecran complet", "विंडो : अर्ध फ़ुल स्क्रीन", "النافذة : شبه ملء الشاشة"),
    "Window : fullscreen (Esc to go back)": ("Fenêtre : plein écran (Échap pour revenir)", "Fereastră : ecran complet (Esc pentru revenire)",
                                             "विंडो : फ़ुल स्क्रीन (वापसी के लिए Esc)", "النافذة : ملء الشاشة (Esc للرجوع)"),
    "Locked : enter a valid key to use the other pages": (
        "Verrouillé : entre une clé valide pour utiliser les autres pages", "Blocat : introdu o cheie validă pentru celelalte pagini",
        "लॉक : अन्य पेज के लिए मान्य कुंजी डालें", "مقفل : أدخل مفتاحًا صالحًا لاستخدام الصفحات الأخرى"),
    "Press a key or a mouse button... (Esc to cancel)": (
        "Appuie sur une touche ou un bouton de souris... (Échap pour annuler)", "Apasă o tastă sau un buton de mouse... (Esc pentru anulare)",
        "कोई कुंजी या माउस बटन दबाएँ... (रद्द करने के लिए Esc)", "اضغط مفتاحًا أو زر ماوس... (Esc للإلغاء)"),
    "{n} macro(s) armed": ("{n} macro(s) armée(s)", "{n} macro-uri armate", "{n} मैक्रो सक्रिय", "تم تفعيل {n} ماكرو"),
    "All macros are disarmed": ("Toutes les macros sont désarmées", "Toate macro-urile sunt dezarmate", "सभी मैक्रो निष्क्रिय", "تم إيقاف تفعيل كل الماكرو"),
    "Recording... ({key} to stop)": ("Enregistrement en cours... ({key} pour arrêter)", "Înregistrare în curs... ({key} pentru oprire)",
                                     "रिकॉर्डिंग जारी... (रोकने के लिए {key})", "جارٍ التسجيل... ({key} للإيقاف)"),
    "Recording finished : {n} event(s)": ("Enregistrement terminé : {n} évènement(s)", "Înregistrare terminată : {n} evenimente",
                                          "रिकॉर्डिंग पूरी : {n} इवेंट", "انتهى التسجيل : {n} حدث"),
    "Nothing to replay : record something first": ("Rien à rejouer : enregistre d'abord quelque chose", "Nimic de redat : înregistrează mai întâi",
                                                   "दोबारा चलाने को कुछ नहीं : पहले रिकॉर्ड करें", "لا شيء لإعادة تشغيله : سجّل شيئًا أولًا"),
    "Nothing to save : record something first": ("Rien à sauvegarder : enregistre d'abord quelque chose", "Nimic de salvat : înregistrează mai întâi",
                                                 "सेव करने को कुछ नहीं : पहले रिकॉर्ड करें", "لا شيء للحفظ : سجّل شيئًا أولًا"),
    "Cannot save : {err}": ("Sauvegarde impossible : {err}", "Nu pot salva : {err}", "सेव नहीं हो सका : {err}", "تعذّر الحفظ : {err}"),
    "Combo « {name} » saved ({n} steps)": ("Combo « {name} » enregistré ({n} étapes)", "Combo « {name} » salvat ({n} pași)",
                                           "कॉम्बो « {name} » सेव ({n} चरण)", "تم حفظ الكومبو « {name} » ({n} خطوة)"),
    ", {n} non-left click(s) ignored": (", {n} clic(s) non gauche ignoré(s)", ", {n} clicuri non-stânga ignorate",
                                        ", {n} गैर-बायाँ क्लिक छोड़े गए", "، تم تجاهل {n} نقرة غير يسارية"),
    "Import failed ({name}) : {err}": ("Import impossible ({name}) : {err}", "Import eșuat ({name}) : {err}",
                                       "इम्पोर्ट विफल ({name}) : {err}", "فشل الاستيراد ({name}) : {err}"),
    "{n} file(s) copied to {path}": ("{n} fichier(s) copié(s) dans {path}", "{n} fișiere copiate în {path}",
                                     "{n} फ़ाइलें {path} में कॉपी हुईं", "تم نسخ {n} ملف إلى {path}"),
    "Combo running : cannot reload right now": ("Combo en cours : recharge impossible pour l'instant", "Combo în curs : nu pot reîncărca acum",
                                                "कॉम्बो चल रहा है : अभी रीलोड नहीं हो सकता", "الكومبو قيد التشغيل : لا يمكن إعادة التحميل الآن"),
    "Starting in {n} s... switch to Roblox": ("Démarrage dans {n} s... passe sur Roblox", "Pornire în {n} s... treci în Roblox",
                                              "{n} सेकंड में शुरू... Roblox पर जाएँ", "البدء بعد {n} ث... انتقل إلى Roblox"),
    "License invalid : {reason}": ("Licence invalide : {reason}", "Licență invalidă : {reason}", "लाइसेंस अमान्य : {reason}", "الترخيص غير صالح : {reason}"),
    "License activated": ("Licence activée", "Licență activată", "लाइसेंस सक्रिय", "تم تفعيل الترخيص"),
    "License removed": ("Licence supprimée", "Licență ștearsă", "लाइसेंस हटाया गया", "تمت إزالة الترخيص"),
    "Hotkeys reset to defaults": ("Raccourcis remis par défaut", "Taste rapide resetate", "हॉटकी डिफ़ॉल्ट पर लौटीं", "تمت إعادة الاختصارات للافتراضي"),
    "Game keys reset to defaults": ("Touches de jeu remises par défaut", "Tastele de joc resetate", "गेम कुंजियाँ डिफ़ॉल्ट पर लौटीं", "تمت إعادة مفاتيح اللعبة للافتراضي"),
    "{app} ready": ("{app} prêt", "{app} este gata", "{app} तैयार", "{app} جاهز"),
    "Language : {name}": ("Langue : {name}", "Limbă : {name}", "भाषा : {name}", "اللغة : {name}"),
    "Theme": ("Thème", "Temă", "थीम", "السمة"),
    "NEON": ("NÉON", "NEON", "नियॉन", "نيون"),
    "CHRISTMAS": ("NOËL", "CRĂCIUN", "क्रिसमस", "الكريسماس"),
    "SNOW : {state}": ("NEIGE : {state}", "ZĂPADĂ : {state}", "बर्फ़ : {state}", "ثلج : {state}"),
    "Merry Christmas !": ("Joyeux Noël !", "Crăciun fericit !", "क्रिसमस की शुभकामनाएँ !", "عيد ميلاد مجيد !"),
}
