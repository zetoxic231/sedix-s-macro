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
    return "\n".join(bidi_visual(shape_arabic(line)) for line in text.split("\n"))


# ---------------------------------------- traductions ----------------------------------------
# "texte anglais": (français, roumain, hindi, arabe)
TR = {
    # --- navigation / titres
    "Macros": ("Macros", "Macro-uri", "मैक्रो", "الماكرو"),
    "Recorder": ("Enregistreur", "Înregistrator", "रिकॉर्डर", "المسجّل"),
    "Combos": ("Combos", "Combo-uri", "कॉम्बो", "الكومبو"),
    "Mouse Jitter": ("Tremblement souris", "Tremur mouse", "माउस कंपन", "اهتزاز الماوس"),
    "Keybinds": ("Touches", "Taste", "कुंजियाँ", "المفاتيح"),
    "Tools": ("Outils", "Unelte", "टूल्स", "الأدوات"),
    "License": ("Licence", "Licență", "लाइसेंस", "الترخيص"),
    "Macro Control": ("Contrôle des macros", "Control macro", "मैक्रो नियंत्रण", "التحكم بالماكرو"),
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
    "Hold": ("Maintenir", "Ține apăsat", "होल्ड", "ضغط مستمر"),
    "Toggle": ("Basculer", "Comutare", "टॉगल", "تبديل"),
    "Min hold (ms)": ("Maintien min. (ms)", "Ținere min. (ms)", "न्यूनतम होल्ड (ms)", "أقل ضغط (ms)"),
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
    "✎ Capture": ("✎ Capturer", "✎ Capturează", "✎ कैप्चर", "✎ التقاط"),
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
}
"""
SEDIX MACRO - macro PvP Blox Fruits (Python, interface bleu néon)

Installation :
    pip install pynput pillow   (tkinter est fourni avec Python)
    Pillow est optionnel : sans lui, le fond utilise assets/background_blur.png.

Lancement :
    python sedix_macro.py
    python sedix_macro.py ma_macro.ahk autre.tgm   (import de combos)

Pages (barre latérale) :
    Macros       liste de macros : déclencheur clavier/souris (Capture), mode Hold
                 ou Toggle, durée mini, sortie clavier/souris, vitesse en
                 pressions/s (curseur + presets), armer/désarmer, Start/Stop All
    Recorder     enregistre tes touches/clics, rejoue, sauvegarde en combo
    Combos       combos intégrés + imports .json .txt .tgm .ahk (dossier macros/)
    Mouse Jitter petit tremblement de souris tant que le déclencheur est tenu
    Keybinds     change les raccourcis globaux ET tes touches de jeu (Z X C V F, emplacements
                 1-6) : les combos et builds s'adaptent à tes réglages Roblox
    Tools        Stay on top, intensité du verre dépoli (Frosted), journal

Licence : si assets/license_public.key existe, une clé valide est exigée (page License) ;
sinon l'appli est libre. Les clés sont créées avec sedix_keygen.py (voir LISEZMOI-licences.md).

Raccourcis globaux par défaut (modifiables dans la page Keybinds, même avec Roblox au premier plan) :
    F6 boucle combo · F7 combo une fois · F8 combo suivant · F9 spam M1
    F10 recharger les combos · F11 enregistrer (Recorder) · F12 STOP
    Ctrl+S (fenêtre active) : sauvegarde immédiate de sedix_config.json

Fond d'écran : assets/background.jpg (ou .png), légèrement flouté (BLUR_RADIUS).

Sécurité : les fichiers importés sont lus comme des DONNÉES (jamais exécutés).
Import .ahk : seules Send / SendInput / Sleep / Click sont converties.
Ce script ne simule que des touches et des clics : il ne lit ni ne modifie
la mémoire du jeu.
"""

import json
import math
import os
import queue
import random
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time
import tkinter as tk
from collections import deque
from datetime import date
from pathlib import Path
from tkinter import filedialog

from pynput import keyboard, mouse
from pynput.keyboard import Key

import sedix_license as lic

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

APP_NAME = "Sedix Macro"

# ----------------------------- CONFIG ---------------------------------

TOOL_SWITCH_DELAY = 0.12
STEP_DELAY = 0.08
LOOP_DELAY = 0.25
M1_INTERVAL = 0.06

BLUR_RADIUS = 3            # flou du fond (0 = net)
BG_BRIGHTNESS = 0.7        # assombrissement du fond (1 = original)

# Version « .exe » (PyInstaller) : tes fichiers (macros/, assets/, sedix_config.json)
# vivent à côté de l'exécutable ; les fichiers de base sont embarqués dans l'exe.
FROZEN = getattr(sys, "frozen", False)
BASE_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
RES_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
MACROS_DIR = BASE_DIR / "macros"
ASSETS_DIR = BASE_DIR / "assets"


def user_config_dir():
    """Dossier stable par utilisateur : la config ne dépend plus de l'endroit où est l'exe."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "SedixMacro"


def writable_dir(path):
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test"
        probe.write_text("ok")
        probe.unlink()
        return True
    except OSError:
        return False


CONFIG_DIR = user_config_dir()
CONFIG_PATH = CONFIG_DIR / "sedix_config.json"
LICENSE_PATH = CONFIG_DIR / "license.key"
LEGACY_CONFIG = BASE_DIR / "sedix_config.json"      # ancien emplacement (repris une fois)


def find_asset(name):
    for d in (ASSETS_DIR, RES_DIR / "assets"):
        if (d / name).exists():
            return d / name
    return None


def seed_user_files():
    """Au 1er lancement de l'exe : copie macros/ et assets/ embarqués à côté de l'exe
    (sans jamais écraser un fichier existant)."""
    if RES_DIR == BASE_DIR:
        return
    for name in ("macros", "assets"):
        src, dst = RES_DIR / name, (MACROS_DIR if name == "macros" else ASSETS_DIR)
        if not src.is_dir():
            continue
        try:
            dst.mkdir(exist_ok=True)
            for f in src.iterdir():
                if f.is_file() and not (dst / f.name).exists():
                    shutil.copy2(f, dst / f.name)
        except OSError:
            pass
SUPPORTED = (".json", ".txt", ".tgm", ".ahk")
MAX_STEPS = 500
MAX_DURATION = 10.0
MAX_FILE_SIZE = 1_000_000

BUILTIN_COMBOS = {
    "Fruit > Epee > Combat": [
        ("tool", "2"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("tool", "3"), ("key", "z", 0.1), ("key", "x", 0.1),
        ("tool", "1"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("click", 0.05), ("click", 0.05), ("click", 0.05),
    ],
    "Epee burst": [
        ("tool", "3"), ("key", "z", 0.1), ("key", "x", 0.1), ("key", "c", 0.1),
        ("key", "v", 0.1), ("wait", 0.15),
        ("click", 0.05), ("click", 0.05),
    ],
    "Fruit hold": [
        ("tool", "2"), ("key", "z", 0.1), ("hold", "x", 0.8),
        ("key", "c", 0.1), ("key", "v", 0.1), ("key", "f", 0.1),
    ],
}

# ------------------------------ LOG -----------------------------------

UI_Q = queue.Queue()


def log(msg):
    UI_Q.put(("log", msg))


# ------------------------- IMPORT / VALIDATION -------------------------

SPECIAL_KEYS = {
    n: getattr(Key, n)
    for n in ("space", "shift", "ctrl", "alt", "enter", "tab", "up", "down", "left", "right")
          + tuple(f"f{i}" for i in range(1, 21))
    if hasattr(Key, n)
}
AHK_ALIASES = {
    "space": "space", "enter": "enter", "return": "enter", "tab": "tab",
    "shift": "shift", "lshift": "shift", "rshift": "shift",
    "ctrl": "ctrl", "control": "ctrl", "lctrl": "ctrl", "rctrl": "ctrl",
    "lcontrol": "ctrl", "rcontrol": "ctrl",
}


def resolve_key(name):
    return SPECIAL_KEYS.get(name, name)


def to_duration(value, default):
    if value is None:
        return default
    try:
        d = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"durée invalide : {value!r}")
    if d < 0 or d > MAX_DURATION:
        raise ValueError(f"durée hors limites (0-{MAX_DURATION}) : {d}")
    return d


def check_key(k):
    k = str(k).lower()
    if k in SPECIAL_KEYS or (len(k) == 1 and k.isalnum()):
        return k
    raise ValueError(f"touche non autorisée : {k!r}")


def parse_step(raw):
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ValueError(f"étape invalide : {raw!r}")
    kind = str(raw[0]).lower()
    args = list(raw[1:])

    if kind == "tool":
        if len(args) != 1:
            raise ValueError("tool attend 1 argument (slot)")
        slot = str(args[0])
        if len(slot) != 1 or not slot.isdigit():
            raise ValueError(f"slot invalide : {slot!r}")
        return ("tool", slot)
    if kind in ("key", "hold"):
        if not args:
            raise ValueError(f"{kind} attend une touche")
        default = 0.1 if kind == "key" else 0.5
        dur = to_duration(args[1] if len(args) > 1 else None, default)
        return (kind, check_key(args[0]), dur)
    if kind == "click":
        return ("click", to_duration(args[0] if args else None, 0.05))
    if kind == "wait":
        if not args:
            raise ValueError("wait attend une durée")
        return ("wait", to_duration(args[0], 0.1))
    raise ValueError(f"type d'étape inconnu : {kind!r}")


def parse_steps(raw_steps):
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("liste d'étapes vide ou invalide")
    if len(raw_steps) > MAX_STEPS:
        raise ValueError(f"trop d'étapes (max {MAX_STEPS})")
    return [parse_step(s) for s in raw_steps]


def read_text(path):
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("fichier trop gros (> 1 Mo)")
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):          # UTF-16 (fréquent en .ahk)
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data:
        raise ValueError("format binaire non supporté")
    return data.decode("utf-8-sig", errors="replace")


# ---- JSON ----

def json_to_macros(data, stem):
    found = {}

    def add(name, steps):
        found[str(name)] = parse_steps(steps)

    if isinstance(data, dict) and "steps" in data:
        add(data.get("name", stem), data["steps"])
    elif isinstance(data, dict) and "macros" in data:
        for i, m in enumerate(data["macros"], 1):
            add(m.get("name", f"{stem} #{i}"), m["steps"])
    elif isinstance(data, dict):
        for name, steps in data.items():
            add(name, steps)
    elif isinstance(data, list) and data and all(isinstance(m, dict) for m in data):
        for i, m in enumerate(data, 1):
            add(m.get("name", f"{stem} #{i}"), m["steps"])
    elif isinstance(data, list):
        add(stem, data)
    else:
        raise ValueError("format JSON non reconnu")
    return found


# ---- TXT ----

def txt_to_macros(text, stem):
    name, steps = stem, []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if body.lower().startswith("name:"):
                name = body[5:].strip() or name
            continue
        try:
            steps.append(parse_step(line.split()))
        except ValueError as e:
            raise ValueError(f"ligne {n} : {e}")
    return {name: parse_steps(steps)}


# ---- AutoHotkey (.ahk) ----

RE_SEND = re.compile(r"^send(?:input|event|play|raw)?\b\s*,?\s*(.*)$", re.I)
RE_SLEEP = re.compile(r"^sleep\b\s*,?\s*(\d+(?:\.\d+)?)", re.I)
RE_CLICK = re.compile(r"^click\b(.*)$", re.I)


def ahk_tokens(arg):
    """Renvoie des (nom, mode) avec mode = press | down | up."""
    i = 0
    while i < len(arg):
        c = arg[i]
        if c == "{":
            j = arg.find("}", i + 1)
            if j == -1:
                return
            parts = arg[i + 1:j].strip().lower().split()
            i = j + 1
            if parts:
                mode = parts[1] if len(parts) > 1 and parts[1] in ("down", "up") else "press"
                yield parts[0], mode
        else:
            i += 1
            if c.isalnum():
                yield c.lower(), "press"


def ahk_to_macros(text, stem):
    steps, pending, ignored = [], {}, 0

    def add_wait(sec):
        sec = min(sec, MAX_DURATION)
        if pending:                       # attente entre down et up -> durée du maintien
            for k in pending:
                pending[k] += sec
        else:
            steps.append(("wait", sec))

    def emit(key, mode):
        is_click = key == "__click__"
        if mode == "down":
            pending[key] = 0.0
            return
        dur = pending.pop(key, None) if mode == "up" else None
        if is_click:
            steps.append(("click", max(dur, 0.05) if dur is not None else 0.05))
        elif dur is not None:
            steps.append(("hold", key, max(dur, 0.05)))
        else:
            steps.append(("key", key, 0.1))

    def norm(name):
        if name in ("click", "lbutton"):
            return "__click__"
        if name in AHK_ALIASES:
            return AHK_ALIASES[name]
        if len(name) == 1 and name.isalnum():
            return name
        return None

    for raw in text.splitlines():
        line = re.split(r"\s;", raw.strip())[0].strip()
        if not line or line.startswith(";"):
            continue
        m = RE_SEND.match(line)
        if m:
            for name, mode in ahk_tokens(m.group(1)):
                key = norm(name)
                if key is None:
                    ignored += 1
                else:
                    emit(key, mode)
            continue
        m = RE_SLEEP.match(line)
        if m:
            add_wait(float(m.group(1)) / 1000.0)
            continue
        m = RE_CLICK.match(line)
        if m:
            rest = m.group(1).lower()
            emit("__click__", "down" if "down" in rest else "up" if "up" in rest else "press")
            continue
        ignored += 1

    for k in list(pending):               # touche jamais relâchée dans le script
        emit(k, "up")

    if len(steps) > MAX_STEPS:
        log(f"[import] {stem}.ahk : tronqué à {MAX_STEPS} étapes")
        steps = steps[:MAX_STEPS]
    if ignored:
        log(f"[import] {stem}.ahk : {ignored} ligne(s)/élément(s) AutoHotkey non supporté(s), ignoré(s)")
    return {stem: parse_steps(steps)}


# ---- Dispatcher ----

def load_file(path):
    path = Path(path)
    suffix = path.suffix.lower()
    text = read_text(path)
    stem = path.stem

    if suffix == ".json":
        return json_to_macros(json.loads(text), stem)
    if suffix == ".txt":
        return txt_to_macros(text, stem)
    if suffix == ".ahk":
        return ahk_to_macros(text, stem)
    if suffix == ".tgm":                   # détection du contenu (format non standardisé)
        head = text.lstrip()[:1]
        if head in ("{", "["):
            return json_to_macros(json.loads(text), stem)
        if re.search(r"^\s*(send\w*|sleep|click)\b", text, re.I | re.M):
            return ahk_to_macros(text, stem)
        return txt_to_macros(text, stem)
    raise ValueError(f"extension non supportée ({', '.join(SUPPORTED)})")


def import_paths(paths):
    result = {}
    for p in paths:
        try:
            loaded = load_file(p)
        except Exception as e:
            log(f"[import] {Path(p).name} ignoré -> {e}")
            continue
        for name, steps in loaded.items():
            base, k = name, 2
            while name in result:
                name = f"{base} ({k})"
                k += 1
            result[name] = steps
        log(f"[import] {Path(p).name} : {len(loaded)} macro(s)")
    return result


def scan_macros_dir():
    if not MACROS_DIR.is_dir():
        return []
    return sorted(p for p in MACROS_DIR.iterdir() if p.suffix.lower() in SUPPORTED)


# ------------------------------ ÉTAT ----------------------------------

kb = None
ms = None
extra_paths = []
COMBOS = {}
combo_names = []
state = {"index": 0, "loop": False, "m1": False, "running": True,
         "busy": False, "abort": False, "focused": False}
lock = threading.Lock()

SYNTH = {}                   # (kind, nom) -> heure du dernier input généré par nous
HELD = set()                 # touches/boutons actuellement enfoncés (vrais inputs)
CAPTURE = {"active": False}
REC = {"on": False, "t0": 0.0, "events": [], "mute": 0.0}

MOUSE_NAMES = ("left", "right", "middle", "x1", "x2")
MOUSE_LABEL = {"left": "Left", "right": "Right", "middle": "Middle",
               "x1": "Button 4", "x2": "Button 5"}
NAMED_KEYS = {"space", "shift", "ctrl", "alt", "enter", "tab", "up", "down", "left", "right"} | \
    {f"f{i}" for i in range(1, 21)}


LICENSE = {"enabled": False, "valid": True, "info": None, "reason": "", "key": "",
           "public": None, "revoked": set(), "hwid": None, "warned": 0.0}


def licensed():
    """Vrai si l'appli peut agir : système de licence désactivé, ou clé valide."""
    return (not LICENSE["enabled"]) or LICENSE["valid"]


def require_license():
    if licensed():
        return True
    now = time.time()
    if now - LICENSE["warned"] > 5:
        LICENSE["warned"] = now
        log("Licence requise : entre ta clé dans la page License")
    return False


def check_license_text(text):
    try:
        info = lic.decode_key(text, LICENSE["public"])
        lic.validate(info, LICENSE["hwid"], date.today(), LICENSE["revoked"])
    except lic.LicenseError as e:
        return False, str(e), None
    return True, "ok", info


def check_stored_license():
    try:
        key = LICENSE_PATH.read_text(encoding="utf-8").strip()
    except OSError:
        key = ""
    if not key:
        LICENSE.update(valid=False, info=None, key="", reason="aucune clé enregistrée")
        return
    ok, msg, info = check_license_text(key)
    LICENSE.update(valid=ok, info=info, key=key, reason="" if ok else msg)


def save_license(text):
    LICENSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = LICENSE_PATH.with_name(LICENSE_PATH.name + ".tmp")
    tmp.write_text(re.sub(r"\s+", "", text) + "\n", encoding="utf-8")
    os.replace(tmp, LICENSE_PATH)


def remove_license():
    try:
        LICENSE_PATH.unlink()
    except FileNotFoundError:
        pass


def init_license():
    """Active le contrôle de licence seulement si une clé publique est embarquée (assets/license_public.key)."""
    LICENSE["hwid"] = lic.machine_id()
    LICENSE["public"] = None
    LICENSE["revoked"] = set()
    pub = find_asset("license_public.key")
    if pub:
        try:
            LICENSE["public"] = lic.parse_public(pub.read_text(encoding="utf-8"))
        except (OSError, lic.LicenseError) as e:
            log(f"Clé publique illisible : {e}")
    rev = find_asset("revoked.txt")
    if rev:
        try:
            LICENSE["revoked"] = {l.strip().lower() for l in rev.read_text(encoding="utf-8").splitlines()
                                  if l.strip() and not l.startswith("#")}
        except OSError:
            pass
    LICENSE["enabled"] = LICENSE["public"] is not None
    if not LICENSE["enabled"]:
        LICENSE.update(valid=True, info=None, reason="")
        log("Système de licence désactivé (aucune clé publique dans assets/)")
        return
    check_stored_license()
    log("Licence valide" if LICENSE["valid"] else f"Licence requise : {LICENSE['reason']}")


DEFAULT_HOTKEYS = {"loop": "f6", "combo": "f7", "next": "f8", "m1": "f9",
                   "reload": "f10", "record": "f11", "stop": "f12"}
HK_ACTIONS = [("loop", "Loop combo"), ("combo", "Run combo once"), ("next", "Next combo"),
              ("m1", "Spam M1"), ("reload", "Reload combos"), ("record", "Record on / off"),
              ("stop", "STOP everything")]
HOTKEYS = dict(DEFAULT_HOTKEYS)
GAME_KEYS = {k: k for k in "zxcvf"}                     # touche « logique » -> touche réellement pressée
SLOT_KEYS = {str(i): str(i) for i in range(1, 7)}       # emplacement logique -> touche réellement pressée
HK_LOOKUP = {}
HELD_HK = set()


def rebuild_hotkeys():
    HK_LOOKUP.clear()
    HK_LOOKUP.update({v: k for k, v in HOTKEYS.items()})


rebuild_hotkeys()


def hk_label(action):
    return HOTKEYS[action].upper()


def set_hotkey(action, name):
    if not valid_token("key", name):
        return False
    old = HOTKEYS[action]
    for other, k in HOTKEYS.items():
        if other != action and k == name:
            HOTKEYS[other] = old
            log(f"{name.upper()} était déjà pris : les deux raccourcis sont échangés")
    HOTKEYS[action] = name
    rebuild_hotkeys()
    return True


def set_game_key(table, logical, name):
    if not valid_token("key", name):
        return False
    table[logical] = name
    return True


def rebuild_combos():
    imported = import_paths(scan_macros_dir() + extra_paths)
    current = combo_names[state["index"]] if combo_names else None

    COMBOS.clear()
    COMBOS.update(BUILTIN_COMBOS)
    for name, steps in imported.items():
        base, k = name, 2
        while name in COMBOS:
            name = f"{base} ({k})"
            k += 1
        COMBOS[name] = steps

    combo_names[:] = list(COMBOS.keys())
    state["index"] = combo_names.index(current) if current in COMBOS else 0
    log(f"{len(combo_names)} combo(s) disponible(s)")


# --------------------------- MOTEUR COMBOS -----------------------------

def press_key(k, duration=0.08):
    key = resolve_key(k)
    SYNTH[("key", k)] = time.time()
    kb.press(key)
    time.sleep(duration)
    kb.release(key)
    SYNTH[("key", k)] = time.time()


def run_step(step):
    kind = step[0]
    if kind == "tool":
        press_key(SLOT_KEYS.get(step[1], step[1]), 0.04)
        time.sleep(TOOL_SWITCH_DELAY)
    elif kind in ("key", "hold"):
        press_key(GAME_KEYS.get(step[1], step[1]), step[2])
        time.sleep(STEP_DELAY)
    elif kind == "click":
        SYNTH[("mouse", "left")] = time.time()
        ms.press(mouse.Button.left)
        time.sleep(step[1])
        ms.release(mouse.Button.left)
        SYNTH[("mouse", "left")] = time.time()
        time.sleep(STEP_DELAY)
    elif kind == "wait":
        time.sleep(step[1])


def run_steps(steps):
    if not require_license():
        return
    with lock:
        if state["busy"]:
            return
        state["busy"] = True
        state["abort"] = False
    try:
        for step in steps:
            if not state["running"] or state["abort"]:
                return
            run_step(step)
    finally:
        state["busy"] = False


def combo_once():
    if combo_names:
        run_steps(COMBOS[combo_names[state["index"]]])


def loop_worker():
    while state["running"]:
        if state["loop"]:
            combo_once()
            time.sleep(LOOP_DELAY)
        else:
            time.sleep(0.05)


def m1_worker():
    while state["running"]:
        if state["m1"]:
            SYNTH[("mouse", "left")] = time.time()
            ms.click(mouse.Button.left)
            time.sleep(M1_INTERVAL)
        else:
            time.sleep(0.05)


# ----------------------- MACROS DÉCLENCHÉES (spam) ----------------------

def clamp(v, lo, hi, default):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, v))


def valid_token(kind, name):
    if kind == "key":
        return name in NAMED_KEYS or (len(name) == 1 and name.isalnum())
    if kind == "mouse":
        return name in MOUSE_NAMES
    return False


def label_of(d):
    name = d["key"]
    if d["kind"] == "mouse":
        return MOUSE_LABEL.get(name, name)
    return name.upper() if len(name) == 1 else name.capitalize()


def describe(d):
    return ("Mouse · " if d["kind"] == "mouse" else "Keyboard · ") + label_of(d)


def macro_summary(m):
    return f"{describe(m['trigger'])} → {label_of(m['output'])}"


def new_macro(n):
    return {"name": f"Macro {n}", "trigger": {"kind": "mouse", "key": "x1"},
            "mode": "hold", "min_hold": 0, "output": {"kind": "key", "key": "e"},
            "pps": 20, "armed": False}


def sanitize_macro(d, idx=1):
    if not isinstance(d, dict):
        raise ValueError("macro invalide")

    def pick(x, default):
        if isinstance(x, dict):
            kind, key = x.get("kind"), str(x.get("key", "")).lower()
            if valid_token(kind, key):
                return {"kind": kind, "key": key}
        return dict(default)

    base = new_macro(idx)
    return {
        "name": (str(d.get("name", base["name"]))[:40].strip() or base["name"]),
        "trigger": pick(d.get("trigger"), base["trigger"]),
        "mode": d.get("mode") if d.get("mode") in ("hold", "toggle") else "hold",
        "min_hold": int(clamp(d.get("min_hold", 0), 0, 2000, 0)),
        "output": pick(d.get("output"), base["output"]),
        "pps": int(clamp(d.get("pps", 20), 1, 100, 20)),
        "armed": bool(d.get("armed", False)),
    }


def plain(m):
    """Copie sans les champs internes (préfixe _) ni les threads."""
    out = {}
    for k, v in m.items():
        if k.startswith("_"):
            continue
        out[k] = dict(v) if isinstance(v, dict) else v
    return out


MACROS = []
JITTER = {"name": "Mouse Jitter", "trigger": {"kind": "mouse", "key": "x2"},
          "mode": "hold", "min_hold": 0, "armed": False, "amp": 6, "interval": 20,
          "_jitter": True}
SETTINGS = {"topmost": False, "frosted": 62, "start_delay": 0}   # start_delay : secondes, 0 = immédiat


def output_tap(out, hold):
    kind, name = out["kind"], out["key"]
    SYNTH[(kind, name)] = time.time()
    if kind == "mouse":
        btn = getattr(mouse.Button, name, None)
        if btn is None:
            return
        ms.press(btn)
        time.sleep(hold)
        ms.release(btn)
    else:
        key = resolve_key(name)
        kb.press(key)
        time.sleep(hold)
        kb.release(key)
    SYNTH[(kind, name)] = time.time()


class Runner:
    """Répète la sortie d'une macro (ou le tremblement de souris) dans un thread."""

    def __init__(self, m):
        self.m = m
        self.active = False
        self._lock = threading.Lock()

    def start(self):
        if not require_license():
            return
        with self._lock:
            if self.active:
                return
            self.active = True
        threading.Thread(target=self._loop, daemon=True).start()
        UI_Q.put(("refresh", None))

    def stop(self):
        if self.active:
            self.active = False
            UI_Q.put(("refresh", None))

    def toggle(self):
        self.stop() if self.active else self.start()

    def _alive(self):
        return self.active and state["running"]

    def _loop(self):
        if self.m.get("_jitter"):
            self._jitter_loop()
        else:
            self._spam_loop()

    def _spam_loop(self):
        m = self.m
        nxt = time.perf_counter()
        while self._alive():
            interval = 1.0 / max(1, m["pps"])
            output_tap(m["output"], min(0.01, interval * 0.4))
            nxt += interval
            delay = nxt - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                nxt = time.perf_counter()

    def _jitter_loop(self):
        m = self.m
        while self._alive():
            amp = int(m["amp"])
            dx, dy = random.randint(-amp, amp), random.randint(-amp, amp)
            half = max(0.002, m["interval"] / 2000.0)
            ms.move(dx, dy)
            time.sleep(half)
            ms.move(-dx, -dy)
            time.sleep(half)


def runner_of(m):
    r = m.get("_runner")
    if r is None:
        r = m["_runner"] = Runner(m)
    return r


def stop_runner(m):
    t = m.pop("_timer", None)
    if t:
        t.cancel()
    r = m.get("_runner")
    if r:
        r.stop()


def stop_all_runners():
    for m in MACROS + [JITTER]:
        stop_runner(m)


def macro_trigger(m, pressed, token):
    r = runner_of(m)
    if m["mode"] == "toggle":
        if pressed:
            r.toggle()
        return
    if pressed:
        delay = m.get("min_hold", 0)
        if delay <= 0:
            r.start()
        else:
            t = threading.Timer(delay / 1000.0, lambda: r.start() if token in HELD else None)
            t.daemon = True
            m["_timer"] = t
            t.start()
    else:
        t = m.pop("_timer", None)
        if t:
            t.cancel()
        r.stop()


def handle_input(kind, name, pressed):
    now = time.time()
    token = (kind, name)
    if now - SYNTH.get(token, 0) < 0.06:      # écho de nos propres inputs
        return
    if pressed:
        if token in HELD:                      # répétition automatique du clavier
            return
        HELD.add(token)
    else:
        HELD.discard(token)

    if CAPTURE["active"]:
        if pressed:
            CAPTURE["active"] = False
            UI_Q.put(("captured", token))
        return
    if REC["on"]:
        if time.perf_counter() >= REC["mute"]:          # ignore le clic sur le bouton qui a lancé l'enregistrement
            REC["events"].append((time.perf_counter() - REC["t0"], kind, name, pressed))
        return
    if state["focused"]:                       # on ne déclenche rien en tapant dans Sedix
        return
    for m in MACROS + [JITTER]:
        if m["armed"] and m["trigger"]["kind"] == kind and m["trigger"]["key"] == name:
            macro_trigger(m, pressed, token)


def key_to_name(key):
    ch = getattr(key, "char", None)
    if ch:
        ch = ch.lower()
        return ch if len(ch) == 1 and ch.isalnum() else None
    name = getattr(key, "name", None)
    if name:
        if name.endswith(("_l", "_r")):
            name = name[:-2]
        if name in NAMED_KEYS:
            return name
    return None


# ----------------------------- ENREGISTREUR -----------------------------

def events_to_steps(events):
    """Événements (t, kind, name, pressed) -> étapes de combo séquentielles."""
    steps, down, last_end, skipped = [], {}, 0.0, 0
    for t, kind, name, pressed in sorted(events, key=lambda e: e[0]):
        tok = (kind, name)
        if pressed:
            down[tok] = t
            continue
        if tok not in down:
            continue
        t0 = down.pop(tok)
        dur = round(max(0.03, min(t - t0, MAX_DURATION)), 3)
        if kind == "mouse" and name != "left":
            skipped += 1
            continue
        gap = t0 - last_end - STEP_DELAY
        if gap > 0.02 and steps:               # pas d'attente avant la 1re action
            steps.append(("wait", round(min(gap, MAX_DURATION), 3)))
        if kind == "mouse":
            steps.append(("click", dur))
        else:
            steps.append(("hold" if dur > 0.25 else "key", name, dur))
        last_end = t
    return steps[:MAX_STEPS], skipped


# ----------------------------- CONFIGURATION ----------------------------

UI_STATE = {"page": "macros", "macro": 0, "combo": None}


def save_config(announce=False):
    data = {"macros": [plain(m) for m in MACROS], "jitter": plain(JITTER),
            "settings": dict(SETTINGS), "ui": dict(UI_STATE),
            "keys": {"hotkeys": dict(HOTKEYS), "moves": dict(GAME_KEYS), "slots": dict(SLOT_KEYS)}}
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_name(CONFIG_PATH.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CONFIG_PATH)                  # écriture atomique : jamais de fichier à moitié écrit
        if announce:
            log(f"Configuration enregistrée : {CONFIG_PATH}")
        return True
    except OSError as e:
        log(f"Sauvegarde impossible ({CONFIG_PATH}) : {e}")
        return False


def load_config():
    MACROS.clear()
    data, source = {}, None
    for path in (CONFIG_PATH, LEGACY_CONFIG):
        if not path.exists():
            continue
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data, source = loaded, path
                break
        except Exception as e:
            backup = path.with_name(path.name + ".bak")
            try:
                shutil.copy2(path, backup)
                log(f"Configuration illisible ({e}) : copie de sécurité {backup.name}")
            except OSError:
                log(f"Configuration illisible ({e})")

    raw = data.get("macros", [])
    for i, d in enumerate(raw if isinstance(raw, list) else [], 1):
        try:
            MACROS.append(sanitize_macro(d, i))
        except ValueError as e:
            log(f"Macro {i} ignorée : {e}")
    if not MACROS:
        m1, m2 = new_macro(1), new_macro(2)
        m2["trigger"]["key"] = "x2"
        m2["output"]["key"] = "q"
        MACROS.extend([m1, m2])

    j = data.get("jitter")
    if isinstance(j, dict):
        try:
            base = sanitize_macro(j, 1)
            JITTER["trigger"] = base["trigger"]
            JITTER["mode"] = base["mode"]
            JITTER["armed"] = base["armed"]
        except ValueError:
            pass
        JITTER["amp"] = int(clamp(j.get("amp", 6), 1, 40, 6))
        JITTER["interval"] = int(clamp(j.get("interval", 20), 5, 100, 20))

    s = data.get("settings")
    if isinstance(s, dict):
        SETTINGS["topmost"] = bool(s.get("topmost", False))
        SETTINGS["frosted"] = int(clamp(s.get("frosted", 62), 20, 100, 62))
        SETTINGS["start_delay"] = int(clamp(s.get("start_delay", 0), 0, 10, 0))

    keys = data.get("keys")
    if isinstance(keys, dict):
        hk = keys.get("hotkeys") if isinstance(keys.get("hotkeys"), dict) else {}
        cand = {a: (str(hk.get(a, "")).lower() if valid_token("key", str(hk.get(a, "")).lower())
                    else d) for a, d in DEFAULT_HOTKEYS.items()}
        if len(set(cand.values())) != len(cand):        # doublon : on revient aux valeurs par défaut
            cand = dict(DEFAULT_HOTKEYS)
        HOTKEYS.clear()
        HOTKEYS.update(cand)
        rebuild_hotkeys()
        for table, name in ((GAME_KEYS, "moves"), (SLOT_KEYS, "slots")):
            src = keys.get(name) if isinstance(keys.get(name), dict) else {}
            for k in list(table):
                v = str(src.get(k, "")).lower()
                table[k] = v if valid_token("key", v) else k

    ui = data.get("ui")
    if isinstance(ui, dict):
        if ui.get("page") in PAGES:
            UI_STATE["page"] = ui["page"]
        UI_STATE["macro"] = int(clamp(ui.get("macro", 0), 0, max(0, len(MACROS) - 1), 0))
        UI_STATE["combo"] = ui["combo"] if isinstance(ui.get("combo"), str) else None

    if source is None:
        log(f"Aucune configuration trouvée : valeurs par défaut ({CONFIG_PATH})")
    elif source == LEGACY_CONFIG and source != CONFIG_PATH:
        log(f"Ancienne configuration reprise depuis {source}")
    else:
        log(f"Configuration chargée : {len(MACROS)} macro(s) · {source}")


def shorten(text, n=92):
    return text if len(text) <= n else "…" + text[-(n - 1):]


def open_folder(path):
    try:
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as e:
        log(f"Impossible d'ouvrir le dossier : {e}")


# ------------------------------ HOTKEYS --------------------------------

def stop_all():
    state.update(loop=False, m1=False, abort=True)
    stop_all_runners()
    UI_Q.put(("refresh", None))
    log("STOP : boucle, spam M1 et macros arrêtés")


def toggle_loop():
    if not state["loop"] and not require_license():
        return
    state["loop"] = not state["loop"]
    UI_Q.put(("refresh", None))
    log(f"Boucle : {'ON' if state['loop'] else 'OFF'}")


def toggle_m1():
    if not state["m1"] and not require_license():
        return
    state["m1"] = not state["m1"]
    UI_Q.put(("refresh", None))
    log(f"Spam M1 : {'ON' if state['m1'] else 'OFF'}")


def next_combo():
    if combo_names:
        state["index"] = (state["index"] + 1) % len(combo_names)
        UI_Q.put(("refresh", None))
        log(f"Combo actif : {combo_names[state['index']]}")


def run_hotkey(action):
    if action == "loop":
        toggle_loop()
    elif action == "combo":
        threading.Thread(target=combo_once, daemon=True).start()
    elif action == "next":
        next_combo()
    elif action == "m1":
        toggle_m1()
    elif action == "reload":
        UI_Q.put(("reload", None))
    elif action == "record":
        UI_Q.put(("rec_toggle", None))
    elif action == "stop":
        stop_all()


def on_press(key):
    name = key_to_name(key)
    if CAPTURE["active"]:                      # en capture, toute touche est à capturer (même un raccourci)
        if key == Key.esc:
            CAPTURE["active"] = False
            UI_Q.put(("captured", None))
        elif name:
            handle_input("key", name, True)
        else:
            log("Touche non supportée (lettres, chiffres, F1-F20, flèches, espace, shift, ctrl, alt...)")
        return
    if name is None:
        return
    action = HK_LOOKUP.get(name)
    if action:
        if name not in HELD_HK:                # ignore la répétition automatique quand on maintient
            HELD_HK.add(name)
            run_hotkey(action)
        return
    handle_input("key", name, True)


def on_release(key):
    name = key_to_name(key)
    if not name:
        return
    HELD_HK.discard(name)
    HELD.discard(("key", name))
    if name not in HK_LOOKUP:
        handle_input("key", name, False)


def on_click(_x, _y, button, pressed):
    name = getattr(button, "name", None)
    if name in MOUSE_NAMES:
        handle_input("mouse", name, pressed)


# ------------------------------- GUI ----------------------------------

W, H = 920, 660
BG = "#03050d"
PANEL = "#071226"
FIELD = "#050d1b"
HOVER_FILL = "#0d2f52"
NEON = "#00e5ff"
NEON2 = "#1f8fff"
NEON_DIM = "#0a4a78"
TEXT = "#bfeaff"
TEXT_DIM = "#4f87a6"
PULSE = ["#00b8d9", "#00d4ff", "#33e8ff", "#7df3ff", "#33e8ff", "#00d4ff"]

FONT = ("Consolas", 11)
FONT_B = ("Consolas", 10, "bold")
FONT_S = ("Consolas", 9)
FONT_XS = ("Consolas", 8)
FONT_SEC = ("Consolas", 9, "bold")

PAGES = ("macros", "recorder", "combos", "mouse", "keys", "tools", "license")
PAGE_LABEL = {"macros": "Macros", "recorder": "Recorder", "combos": "Combos",
              "mouse": "Mouse Jitter", "keys": "Keybinds", "tools": "Tools",
              "license": "License"}
PAGE_TITLE = {"macros": "Macro Control", "recorder": "Recorder", "combos": "Combos",
              "mouse": "Mouse Jitter", "keys": "Keybinds", "tools": "Tools",
              "license": "License"}
FROST_STEPS = (100, 80, 62, 40, 20)


def hex_to_rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Background:
    """Fond flouté (Pillow) + panneaux « verre » ; repli sur un PNG pré-flouté."""

    def __init__(self):
        self.pil = None
        self.photo = None
        if HAS_PIL:
            for name in ("background.jpg", "background.jpeg", "background.png"):
                p = find_asset(name)
                if p is None:
                    continue
                try:
                    img = Image.open(p).convert("RGB")
                    img = ImageOps.fit(img, (W, H), centering=(0.62, 0.25))
                    if BLUR_RADIUS > 0:
                        img = img.filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
                    img = ImageEnhance.Brightness(img).enhance(BG_BRIGHTNESS)
                    self.pil = img
                    self.photo = ImageTk.PhotoImage(img)
                    break
                except Exception as e:
                    log(f"Fond ignoré ({name}) : {e}")
        if self.photo is None:
            fallback = find_asset("background_blur.png")
            if fallback:
                try:
                    self.photo = tk.PhotoImage(file=str(fallback))
                except tk.TclError as e:
                    log(f"Fond de secours illisible : {e}")

    def glass(self, box, alpha, tint=(4, 10, 28)):
        if self.pil is None:
            return None
        crop = self.pil.crop(box).filter(ImageFilter.GaussianBlur(3))
        return ImageTk.PhotoImage(Image.blend(crop, Image.new("RGB", crop.size, tint), alpha))


class GlassPanel:
    """Panneau translucide : bordure qui « respire », coins HUD, reflet qui balaie le bord."""

    def __init__(self, app, box, tag, phase):
        self.app, self.cv, self.box, self.phase = app, app.cv, box, phase
        x0, y0, x1, y1 = box
        self.photo = app.bg.glass(box, app.alpha())
        if self.photo:
            self.img = self.cv.create_image(x0, y0, image=self.photo, anchor="nw", tags=(tag,))
        else:
            self.img = self.cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline="", tags=(tag,))
        self.glow = self.cv.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, outline=NEON_DIM,
                                             tags=(tag,))
        self.border = self.cv.create_rectangle(x0, y0, x1, y1, outline=NEON_DIM, tags=(tag,))
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            self.cv.create_line(cx, cy, cx + dx * 14, cy, fill=NEON, width=2, tags=(tag,))
            self.cv.create_line(cx, cy, cx, cy + dy * 14, fill=NEON, width=2, tags=(tag,))
        self.sweep = self.cv.create_line(-10, -10, -10, -10, fill="#a8f6ff", width=2, tags=(tag,))
        self.tag = tag

    def set_alpha(self):
        photo = self.app.bg.glass(self.box, self.app.alpha())
        if photo:
            self.photo = photo
            self.cv.itemconfig(self.img, image=photo)

    def tick(self, t, locked):
        if self.app.page_of(self.tag) not in ("*", self.app.page):
            return
        k = (math.sin(t * 1.6 + self.phase) + 1) / 2
        self.cv.itemconfig(self.border, outline=mix(NEON_DIM, NEON, 0.25 + 0.55 * k))
        self.cv.itemconfig(self.glow, outline=mix(BG, NEON_DIM, 0.35 + 0.45 * k))
        if locked:
            return
        x0, y0, x1, _ = self.box
        length = 80
        p = ((t * 0.30 + self.phase / 6.28) % 1.0) * ((x1 - x0) + length) - length
        a, b = x0 + max(0, p), x0 + min(x1 - x0, p + length)
        if b - a < 2:
            self.cv.coords(self.sweep, -10, -10, -10, -10)
        else:
            self.cv.coords(self.sweep, a, y0, b, y0)


class NeonButton:
    """Bouton dessiné sur le canvas : survol, appui (flash) et état actif animés."""

    def __init__(self, app, box, text, cmd, tag, page="*", left=False,
                 on_fill=NEON, on_text=BG):
        self.app, self.cv, self.box, self.cmd, self.page = app, app.cv, box, cmd, page
        self.on_fill, self.on_text = on_fill, on_text
        x0, y0, x1, y1 = box
        self.rect = self.cv.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=NEON_DIM,
                                             tags=(tag,))
        self.accent = None
        if left:
            self.accent = self.cv.create_rectangle(x0, y0, x0 + 3, y1, fill=PANEL, outline="",
                                                   tags=(tag,))
            self.label = self.cv.create_text(x0 + 16, (y0 + y1) // 2, text=text, anchor="w",
                                             fill=NEON, font=FONT_B, tags=(tag,))
        else:
            self.label = self.cv.create_text((x0 + x1) // 2, (y0 + y1) // 2, text=text,
                                             fill=NEON, font=FONT_B, tags=(tag,))
        self.hover = self.on = self.flash = 0.0
        self.hovering = self.active = False
        app.buttons.append(self)

    def visible(self):
        return self.page == "*" or self.page == self.app.page

    def contains(self, x, y):
        x0, y0, x1, y1 = self.box
        return self.visible() and x0 <= x <= x1 and y0 <= y <= y1

    def set_text(self, text):
        self.cv.itemconfig(self.label, text=text)

    def tick(self):
        if not self.visible():
            return
        self.hover += ((1.0 if self.hovering else 0.0) - self.hover) * 0.25
        self.on += ((1.0 if self.active else 0.0) - self.on) * 0.25
        self.flash *= 0.8
        fill = mix(PANEL, self.on_fill, self.on)
        fill = mix(fill, HOVER_FILL, self.hover * (1 - self.on) * 0.9)
        fill = mix(fill, "#ffffff", self.flash * 0.5)
        self.cv.itemconfig(self.rect, fill=fill,
                           outline=mix(NEON_DIM, NEON, max(self.hover, self.on)))
        self.cv.itemconfig(self.label, fill=mix(NEON, self.on_text, self.on))
        if self.accent:
            self.cv.itemconfig(self.accent, fill=mix(PANEL, NEON, self.on))


class Slider:
    """Curseur horizontal dessiné sur le canvas (glisser ou cliquer)."""

    def __init__(self, app, x0, x1, y, lo, hi, tag, page, on_change, on_release=None):
        self.app, self.cv = app, app.cv
        self.x0, self.x1, self.y, self.lo, self.hi = x0, x1, y, lo, hi
        self.page, self.on_change, self.on_release = page, on_change, on_release
        self.value = lo
        self.track = self.cv.create_line(x0, y, x1, y, fill=NEON_DIM, width=4, capstyle="round",
                                         tags=(tag,))
        self.fill = self.cv.create_line(x0, y, x0, y, fill=NEON, width=4, capstyle="round",
                                        tags=(tag,))
        self.knob = self.cv.create_oval(x0 - 8, y - 8, x0 + 8, y + 8, fill=BG, outline=NEON,
                                        width=2, tags=(tag,))
        app.sliders.append(self)
        self.place()

    def visible(self):
        return self.page == self.app.page

    def hit(self, x, y):
        return self.visible() and self.x0 - 10 <= x <= self.x1 + 10 and abs(y - self.y) <= 12

    def place(self):
        frac = (self.value - self.lo) / float(self.hi - self.lo)
        x = self.x0 + frac * (self.x1 - self.x0)
        self.cv.coords(self.fill, self.x0, self.y, x, self.y)
        self.cv.coords(self.knob, x - 8, self.y - 8, x + 8, self.y + 8)

    def set(self, v):
        v = int(max(self.lo, min(self.hi, round(v))))
        if v != self.value:
            self.value = v
            self.place()

    def drag_to(self, x):
        frac = (x - self.x0) / float(self.x1 - self.x0)
        v = int(max(self.lo, min(self.hi, round(self.lo + frac * (self.hi - self.lo)))))
        self.value = v
        self.place()
        self.on_change(v)

    def tick(self, locked):
        if self.visible() and not locked:
            self.place()


class TextLines:
    """Zone de texte à lignes fixes (les plus anciennes s'estompent)."""

    def __init__(self, app, x, y, n, lh, tag):
        self.cv, self.n = app.cv, n
        self.items = [app.cv.create_text(x, y + i * lh, anchor="nw", text="", fill=TEXT,
                                         font=FONT_S, tags=(tag,)) for i in range(n)]

    def set(self, lines):
        lines = list(lines)[-self.n:]
        padded = [""] * (self.n - len(lines)) + lines
        for i, (tid, txt) in enumerate(zip(self.items, padded)):
            self.cv.itemconfig(tid, text=txt, fill=mix(TEXT_DIM, "#e6fbff", (i + 1) / self.n))


class KeyPicker:
    """Type (clavier/souris) + touche + bouton Capture, lié à un dict {kind, key}."""

    def __init__(self, app, x, y, tag, page, target_fn):
        self.app, self.cv, self.target_fn = app, app.cv, target_fn
        self.capturing = False
        self.kind_btn = NeonButton(app, (x, y, x + 120, y + 28), "Keyboard ▾", self.cycle_kind,
                                   tag, page)
        kx = x + 128
        self.cv.create_rectangle(kx, y, kx + 138, y + 28, fill=FIELD, outline=NEON_DIM, tags=(tag,))
        self.val = self.cv.create_text(kx + 69, y + 14, text="", fill=NEON, font=FONT_B,
                                       tags=(tag,))
        self.cap_btn = NeonButton(app, (kx + 146, y, kx + 242, y + 28), "✎ Capture", self.capture,
                                  tag, page)

    def cycle_kind(self):
        d = self.target_fn()
        if not d:
            return
        d["kind"] = "mouse" if d["kind"] == "key" else "key"
        if not valid_token(d["kind"], d["key"]):
            d["key"] = "x1" if d["kind"] == "mouse" else "e"
        self.app.changed()

    def capture(self):
        self.app.start_capture(self)

    def apply(self, token):
        d = self.target_fn()
        if d:
            d["kind"], d["key"] = token
        self.app.changed()

    def refresh(self):
        d = self.target_fn()
        if not d:
            return
        self.kind_btn.set_text(("Mouse" if d["kind"] == "mouse" else "Keyboard") + " ▾")
        self.cv.itemconfig(self.val, text="press a key…" if self.capturing else label_of(d))


class BindPicker:
    """Case « touche » + bouton Capture, liée à un getter/setter (clavier uniquement)."""

    def __init__(self, app, x, y, tag, page, get, set_):
        self.app, self.cv, self.get, self.set_ = app, app.cv, get, set_
        self.capturing = False
        self.cv.create_rectangle(x, y, x + 70, y + 28, fill=FIELD, outline=NEON_DIM, tags=(tag,))
        self.val = self.cv.create_text(x + 35, y + 14, text="", fill=NEON, font=FONT_B, tags=(tag,))
        NeonButton(app, (x + 78, y, x + 168, y + 28), "✎ Capture",
                   lambda: app.start_capture(self), tag, page)
        app.binders.append(self)

    def apply(self, token):
        kind, name = token
        if kind != "key":
            log("Clavier uniquement pour cette touche")
        else:
            self.set_(name)
        self.app.changed()

    def refresh(self):
        self.cv.itemconfig(self.val, text="…" if self.capturing else self.get().upper())


class Stepper:
    """− valeur + (pas fixe)."""

    def __init__(self, app, x, y, tag, page, get, set_, step, lo, hi):
        self.cv, self.get, self.set_, self.step, self.lo, self.hi = app.cv, get, set_, step, lo, hi
        NeonButton(app, (x, y, x + 24, y + 28), "−", lambda: self.bump(-1), tag, page)
        self.val = self.cv.create_text(x + 50, y + 14, text="0", fill=NEON, font=FONT_B,
                                       tags=(tag,))
        NeonButton(app, (x + 76, y, x + 100, y + 28), "+", lambda: self.bump(1), tag, page)

    def bump(self, d):
        self.set_(max(self.lo, min(self.hi, self.get() + d * self.step)))

    def refresh(self):
        self.cv.itemconfig(self.val, text=str(self.get()))


class RowList:
    """Liste à lignes fixes : défilement, survol, sélection qui glisse."""

    def __init__(self, app, x0, x1, top, row_h, rows, tag, page):
        self.app, self.cv, self.page = app, app.cv, page
        self.x0, self.x1, self.top, self.row_h, self.rows = x0, x1, top, row_h, rows
        self.scroll, self.hover, self.sel_y, self.sel_target = 0, None, None, -100
        self.hover_bar = self.cv.create_rectangle(-100, -100, -100, -100, fill="#0b2a46",
                                                  outline="", tags=(tag,))
        self.sel_bar = self.cv.create_rectangle(-100, -100, -100, -100, fill="", outline=NEON,
                                                width=2, tags=(tag,))
        self.thumb = self.cv.create_rectangle(-10, -10, -10, -10, fill=NEON_DIM, outline="",
                                              tags=(tag,))

    # à fournir par les sous-classes : count(), selected(), select(i), draw_rows()
    def visible(self):
        return self.app.page == self.page

    def row_at(self, x, y):
        if self.visible() and self.x0 <= x <= self.x1 and \
                self.top <= y < self.top + self.rows * self.row_h:
            i = int((y - self.top) // self.row_h) + self.scroll
            if 0 <= i < self.count():
                return i
        return None

    def layout(self):
        n = self.count()
        self.scroll = max(0, min(self.scroll, max(0, n - self.rows)))
        sel = self.selected()
        vis = sel >= 0 and self.scroll <= sel < self.scroll + self.rows
        self.sel_target = self.top + (sel - self.scroll) * self.row_h if vis else -100
        self.draw_rows()

    def refresh(self):
        sel = self.selected()
        if sel >= 0:
            if sel < self.scroll:
                self.scroll = sel
            elif sel >= self.scroll + self.rows:
                self.scroll = sel - self.rows + 1
        self.layout()

    def wheel(self, d):
        if self.count() > self.rows:
            self.scroll += d
            self.layout()

    def tick(self, locked):
        if not self.visible() or locked:
            return
        if self.sel_y is None:
            self.sel_y = self.sel_target
        self.sel_y += (self.sel_target - self.sel_y) * 0.35
        y = self.sel_y
        self.cv.coords(self.sel_bar, self.x0, y + 1, self.x1, y + self.row_h - 2)
        hr = self.hover
        ok = hr is not None and hr != self.selected() and self.scroll <= hr < self.scroll + self.rows
        hy = self.top + (hr - self.scroll) * self.row_h if ok else -100
        self.cv.coords(self.hover_bar, self.x0, hy + 1, self.x1, hy + self.row_h - 2)
        n = self.count()
        if n > self.rows:
            total = self.rows * self.row_h
            h = max(20, total * self.rows // n)
            ty = self.top + (total - h) * self.scroll // (n - self.rows)
            self.cv.coords(self.thumb, self.x1 - 3, ty, self.x1 - 1, ty + h)
        else:
            self.cv.coords(self.thumb, -10, -10, -10, -10)


class MacroList(RowList):
    """Cartes de macros : nom, déclencheur → sortie, interrupteur « armé » animé."""

    def __init__(self, app, tag):
        super().__init__(app, 224, 466, 146, 70, 6, tag, "macros")
        cv = app.cv
        self.view, self.query = [], ""
        self.names, self.subs, self.tracks, self.knobs = [], [], [], []
        for i in range(self.rows):
            ry = self.top + i * self.row_h
            self.names.append(cv.create_text(self.x0 + 12, ry + 24, anchor="w", text="",
                                             fill=TEXT, font=("Consolas", 11, "bold"), tags=(tag,)))
            self.subs.append(cv.create_text(self.x0 + 12, ry + 46, anchor="w", text="",
                                            fill=TEXT_DIM, font=FONT_XS, tags=(tag,)))
            cy = ry + self.row_h // 2
            self.tracks.append(cv.create_line(self.x1 - 52, cy, self.x1 - 26, cy, width=16,
                                              capstyle="round", fill="", tags=(tag,)))
            self.knobs.append(cv.create_oval(0, 0, 0, 0, fill="", outline="", tags=(tag,)))

    def rebuild_view(self):
        q = self.query.strip().lower()
        self.view = [m for m in MACROS if q in m["name"].lower()]

    def count(self):
        return len(self.view)

    def selected(self):
        try:
            return self.view.index(self.app.cur)
        except ValueError:
            return -1

    def select(self, i):
        self.app.cur = self.view[i]

    def pill_hit(self, x):
        return x >= self.x1 - 64

    def draw_rows(self):
        cv = self.cv
        for i in range(self.rows):
            idx = self.scroll + i
            if idx < len(self.view):
                m = self.view[idx]
                running = m.get("_runner") is not None and m["_runner"].active
                cv.itemconfig(self.names[i], text=m["name"][:22],
                              fill="#ffffff" if idx == self.selected() else TEXT)
                cv.itemconfig(self.subs[i], text=macro_summary(m)[:34],
                              fill=NEON if running else TEXT_DIM)
            else:
                cv.itemconfig(self.names[i], text="")
                cv.itemconfig(self.subs[i], text="")
                cv.itemconfig(self.tracks[i], fill="")
                cv.itemconfig(self.knobs[i], fill="", outline="")

    def tick(self, locked):
        super().tick(locked)
        if not self.visible() or locked:
            return
        for i in range(self.rows):
            idx = self.scroll + i
            if idx >= len(self.view):
                continue
            m = self.view[idx]
            target = 1.0 if m["armed"] else 0.0
            pos = m.get("_pos", target)
            pos += (target - pos) * 0.3
            m["_pos"] = pos
            cy = self.top + i * self.row_h + self.row_h // 2
            kx = self.x1 - 52 + pos * 26
            self.cv.itemconfig(self.tracks[i], fill=mix("#123a5c", NEON, pos))
            self.cv.coords(self.knobs[i], kx - 6, cy - 6, kx + 6, cy + 6)
            self.cv.itemconfig(self.knobs[i], fill=mix(TEXT, BG, pos), outline="")


class ComboList(RowList):
    def __init__(self, app, tag):
        super().__init__(app, 224, 548, 104, 28, 18, tag, "combos")
        self.items = [app.T(236, self.top + i * self.row_h + 14, "", tag, TEXT, FONT)
                      for i in range(self.rows)]

    def count(self):
        return len(combo_names)

    def selected(self):
        return state["index"] if combo_names else -1

    def select(self, i):
        state["index"] = i

    def draw_rows(self):
        for i, tid in enumerate(self.items):
            idx = self.scroll + i
            if idx < len(combo_names):
                name = combo_names[idx]
                name = name if len(name) <= 36 else name[:35] + "…"
                self.cv.itemconfig(tid, text=name,
                                   fill="#ffffff" if idx == state["index"] else TEXT)
            else:
                self.cv.itemconfig(tid, text="")


class SedixApp:
    def __init__(self, root):
        self.root = root
        self.t = 0.0
        self.settled = False
        self.slide_until = 0.0
        self.gen, self.off = {}, {}
        self.page = UI_STATE["page"] if UI_STATE["page"] in PAGES else "macros"
        if not licensed():
            self.page = "license"                 # sans clé valide, on arrive directement sur l'activation
        elif self.page == "license":
            self.page = "macros"
        self.buttons, self.sliders, self.panels = [], [], []
        self.nav = {}
        self.binders = []
        self.drag = None
        self.capture_picker = None
        self.query = ""
        self.cur = MACROS[min(max(int(UI_STATE['macro']), 0), len(MACROS) - 1)] if MACROS else None
        self.log_buf = deque(maxlen=300)
        self.toast_t = -99.0
        self._save_pending = False
        self._rec_key = None
        self._lic_t = 0.0
        self._page_tags = {}

        root.title(APP_NAME)
        root.geometry(f"{W}x{H}")
        root.resizable(False, False)
        root.configure(bg=BG)
        root.attributes("-topmost", SETTINGS["topmost"])

        self.cv = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0, bd=0)
        self.cv.pack()
        self.bg = Background()
        if self.bg.photo:
            self.cv.create_image(0, 0, image=self.bg.photo, anchor="nw")

        self.build_sidebar()
        self.build_topbar()
        self.build_macros()
        self.build_recorder()
        self.build_combos()
        self.build_mouse()
        self.build_keys()
        self.build_tools()
        self.build_license()
        self.toast = self.cv.create_text(558, 651, text="", fill=TEXT_DIM, font=FONT_XS)
        for p in PAGES:
            if p != self.page:
                self.cv.itemconfigure(f"pg_{p}", state="hidden")

        c = self.cv
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", self.on_leave)
        c.bind("<Button-1>", self.on_click)
        c.bind("<B1-Motion>", self.on_drag)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<MouseWheel>", lambda e: self.on_wheel(-1 if e.delta > 0 else 1))
        c.bind("<Button-4>", lambda e: self.on_wheel(-1))
        c.bind("<Button-5>", lambda e: self.on_wheel(1))
        root.bind("<Control-s>", lambda e: save_config(True))
        root.bind("<FocusIn>", lambda e: state.update(focused=True))
        root.bind("<FocusOut>", lambda e: state.update(focused=False))
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.refresh()
        self.intro()
        self.tick()
        self.poll()

    # --------------------------- helpers de dessin ---------------------------
    def alpha(self):
        return SETTINGS["frosted"] / 100.0 * 0.85

    def sync_ui_state(self):
        UI_STATE["page"] = self.page
        UI_STATE["macro"] = MACROS.index(self.cur) if self.cur in MACROS else 0
        UI_STATE["combo"] = combo_names[state["index"]] if combo_names else None

    def page_of(self, tag):
        return tag[3:] if tag.startswith("pg_") else "*"

    def T(self, x, y, text, tag, fill=TEXT, font=FONT_S, anchor="w"):
        return self.cv.create_text(x, y, text=text, fill=fill, font=font, anchor=anchor,
                                   tags=(tag,))

    def card(self, box, title, sub, tag):
        x0, y0, x1, y1 = box
        self.cv.create_rectangle(x0, y0, x1, y1, outline=NEON_DIM, tags=(tag,))
        self.cv.create_rectangle(x0, y0, x0 + 3, y1, fill=NEON, outline="", tags=(tag,))
        self.T(x0 + 16, y0 + 14, title, tag, NEON2, FONT_SEC)
        self.T(x0 + 16, y0 + 30, sub, tag, TEXT_DIM, FONT_XS)

    def entry(self, geom, tag):
        x, y, w, h = geom
        e = tk.Entry(self.root, bg=FIELD, fg=TEXT, insertbackground=NEON, relief="flat", bd=0,
                     highlightthickness=1, highlightbackground=NEON_DIM, highlightcolor=NEON,
                     font=FONT, selectbackground=NEON_DIM)
        self.cv.create_window(x, y, window=e, anchor="nw", width=w, height=h, tags=(tag,))
        return e

    def panel(self, box, tag, phase):
        self.panels.append(GlassPanel(self, box, tag, phase))

    # ------------------------------ construction -------------------------------
    def build_sidebar(self):
        tag = "side"
        self.panel((16, 16, 196, 644), tag, 0.0)
        self.logo = self.T(34, 50, "SEDIX", tag, NEON, ("Segoe UI", 20, "bold"))
        self.logo_sub = self.T(34, 74, "MACRO  ·  v1.0", tag, NEON2, ("Consolas", 8, "bold"))
        for i, p in enumerate(PAGES):
            y = 104 + i * 44
            self.nav[p] = NeonButton(self, (28, y, 184, y + 36), PAGE_LABEL[p],
                                     lambda p=p: self.show_page(p), tag, "*", left=True,
                                     on_fill="#0b3a5e", on_text="#ffffff")
        self.T(30, 610, "engine armed globally", tag, TEXT_DIM, FONT_XS)
        self.T(30, 624, "Ctrl+S quick save", tag, TEXT_DIM, FONT_XS)

    def build_topbar(self):
        tag = "top"
        self.panel((212, 16, 904, 60), tag, 1.3)
        self.title = self.T(232, 38, "◆  Macro Control", tag, "#ffffff", ("Segoe UI", 13, "bold"))
        self.cv.create_rectangle(520, 24, 614, 52, outline=NEON_DIM, tags=(tag,))
        self.armed_txt = self.T(567, 38, "● 0 ARMED", tag, NEON, FONT_B, "center")
        self.b_top = NeonButton(self, (624, 24, 764, 52), "Stay on Top: OFF", self.toggle_top, tag)
        self.b_frost = NeonButton(self, (772, 24, 896, 52), "Frosted: 62%", self.cycle_frost, tag)

    def build_macros(self):
        tag, pg = "pg_macros", "macros"
        self.panel((212, 76, 476, 644), tag, 0.7)
        self.panel((488, 76, 904, 644), tag, 2.2)
        self.T(228, 94, "MACROS", tag, NEON2, FONT_SEC)
        NeonButton(self, (396, 82, 466, 106), "+ New", self.new_macro_clicked, tag, pg)
        self.search = self.entry((224, 112, 242, 24), tag)
        self.search.bind("<KeyRelease>", lambda e: self.on_search())
        self.mlist = MacroList(self, tag)
        NeonButton(self, (224, 584, 342, 620), "▶ Start All", self.start_all, tag, pg)
        NeonButton(self, (350, 584, 466, 620), "■ Stop All", self.stop_all_macros, tag, pg)

        self.name_entry = self.entry((500, 86, 160, 26), tag)
        self.name_entry.bind("<KeyRelease>", lambda e: self.on_rename())
        self.summary = self.T(894, 99, "", tag, NEON, FONT_XS, "e")
        NeonButton(self, (500, 122, 590, 150), "Duplicate", self.duplicate_macro, tag, pg)
        NeonButton(self, (598, 122, 676, 150), "Delete", self.delete_macro, tag, pg)
        NeonButton(self, (770, 122, 832, 150), "Start", self.start_current, tag, pg)
        NeonButton(self, (840, 122, 896, 150), "Stop", self.stop_current, tag, pg)

        self.card((498, 160, 894, 300), "TRIGGER", "what starts this macro", tag)
        self.trig_picker = KeyPicker(self, 514, 204, tag, pg,
                                     lambda: self.cur["trigger"] if self.cur else None)
        self.T(514, 258, "Mode", tag, TEXT)
        self.b_mode = NeonButton(self, (560, 244, 650, 272), "Hold ▾", self.cycle_mode, tag, pg)
        self.T(666, 258, "Min hold (ms)", tag, TEXT)
        self.hold_step = Stepper(self, 770, 244, tag, pg,
                                 lambda: self.cur["min_hold"] if self.cur else 0,
                                 self.set_min_hold, 25, 0, 2000)
        self.T(514, 288, "0 = any tap  ·  Toggle: press once to start, again to stop", tag,
               TEXT_DIM, FONT_XS)

        self.card((498, 310, 894, 420), "OUTPUT", "what the macro performs", tag)
        self.out_picker = KeyPicker(self, 514, 352, tag, pg,
                                    lambda: self.cur["output"] if self.cur else None)

        self.card((498, 430, 894, 560), "SPEED", "how fast the output repeats", tag)
        self.pps_slider = Slider(self, 514, 760, 490, 1, 100, tag, pg, self.set_pps_drag,
                                 on_release=self.changed)
        self.pps_txt = self.T(776, 490, "", tag, NEON, FONT_B)
        self.chips = []
        for i, v in enumerate((10, 20, 30, 50, 100)):
            b = NeonButton(self, (514 + i * 62, 512, 570 + i * 62, 540), str(v),
                           lambda v=v: self.set_pps(v), tag, pg)
            b.value = v
            self.chips.append(b)
        self.T(514, 396, "The output is tapped again and again at the speed set below.", tag,
               TEXT_DIM, FONT_XS)
        self.T(498, 580, "Start / Stop test the selected macro.", tag, TEXT_DIM, FONT_XS)
        self.T(498, 596, "Fires only while armed and Sedix is not focused.", tag, TEXT_DIM, FONT_XS)

    def build_recorder(self):
        tag, pg = "pg_recorder", "recorder"
        self.panel((212, 76, 904, 236), tag, 0.4)
        self.panel((212, 248, 904, 644), tag, 1.9)
        self.T(228, 94, "RECORDER", tag, NEON2, FONT_SEC)
        self.T(228, 112, "Record your keys and left clicks with their timings, replay them or save them as a combo.",
               tag, TEXT_DIM, FONT_XS)
        self.b_rec = NeonButton(self, (228, 128, 388, 164), "● RECORD", self.click_rec, tag, pg)
        self.b_play = NeonButton(self, (396, 128, 556, 164), "PLAY  ▶", self.rec_play, tag, pg)
        NeonButton(self, (564, 128, 724, 164), "CLEAR", self.rec_clear, tag, pg)
        self.T(228, 196, "Name", tag, TEXT)
        self.rec_name = self.entry((276, 182, 224, 28), tag)
        NeonButton(self, (516, 182, 676, 210), "SAVE AS COMBO", self.rec_save, tag, pg)
        self.rec_status = self.T(228, 224, "", tag, NEON, FONT_S)
        self.T(228, 262, "EVENTS", tag, NEON2, FONT_SEC)
        self.rec_lines = TextLines(self, 228, 284, 19, 18, tag)

    def build_combos(self):
        tag, pg = "pg_combos", "combos"
        self.panel((212, 76, 560, 644), tag, 0.9)
        self.panel((572, 76, 904, 644), tag, 2.6)
        self.T(228, 92, "COMBOS", tag, NEON2, FONT_SEC)
        self.clist = ComboList(self, tag)
        x0, x1 = 588, 888
        NeonButton(self, (x0, 92, x1, 128), "IMPORT  .json .txt .tgm .ahk", self.do_import, tag, pg)
        self.b_reload_c = NeonButton(self, (x0, 136, x1, 172), "RELOAD", self.reload, tag, pg)
        self.b_run_c = NeonButton(self, (x0, 196, x1, 232), "RUN  ▶", self.click_run, tag, pg)
        self.b_loop = NeonButton(self, (x0, 240, x1, 276), "LOOP : OFF  (F6)", self.click_loop, tag, pg)
        self.b_m1 = NeonButton(self, (x0, 284, x1, 320), "SPAM M1 : OFF  (F9)", self.click_m1, tag, pg)
        self.b_stop_c = NeonButton(self, (x0, 328, x1, 364), "STOP  ■", stop_all, tag, pg)
        self.hint_next = self.T(588, 392, "", tag, TEXT_DIM, FONT_XS)
        self.hint_delay = self.T(588, 408, "", tag, TEXT_DIM, FONT_XS)
        self.T(588, 424, "Files: macros/ (.json .txt .tgm .ahk)", tag,
               TEXT_DIM, FONT_XS)

    def build_mouse(self):
        tag, pg = "pg_mouse", "mouse"
        self.panel((212, 76, 904, 420), tag, 0.2)
        self.panel((212, 432, 904, 644), tag, 1.1)
        self.T(228, 94, "MOUSE JITTER", tag, NEON2, FONT_SEC)
        self.T(228, 112, "Shakes the cursor by a few pixels while the trigger is held (or toggled).",
               tag, TEXT_DIM, FONT_XS)
        self.b_jit = NeonButton(self, (228, 128, 388, 164), "JITTER : OFF", self.toggle_jitter, tag, pg)
        self.T(228, 190, "TRIGGER", tag, NEON2, FONT_SEC)
        self.jit_picker = KeyPicker(self, 228, 202, tag, pg, lambda: JITTER["trigger"])
        self.T(228, 262, "Mode", tag, TEXT)
        self.b_jmode = NeonButton(self, (276, 248, 366, 276), "Hold ▾", self.cycle_jmode, tag, pg)
        self.T(228, 310, "Amplitude (px)", tag, TEXT)
        self.amp_slider = Slider(self, 360, 640, 310, 1, 40, tag, pg, self.set_amp,
                                 on_release=self.changed)
        self.amp_txt = self.T(660, 310, "", tag, NEON, FONT_B)
        self.T(228, 354, "Interval (ms)", tag, TEXT)
        self.int_slider = Slider(self, 360, 640, 354, 5, 100, tag, pg, self.set_interval,
                                 on_release=self.changed)
        self.int_txt = self.T(660, 354, "", tag, NEON, FONT_B)
        for i, line in enumerate((
                "How it works",
                "Each step moves the mouse by a random offset in [-amplitude, +amplitude]",
                "then moves it back, so the cursor never drifts away.",
                "Arm it with the switch above; it only fires while Sedix is not focused.",
                "Stop everything at any time with the STOP hotkey (Keybinds page).")):
            self.T(228, 452 + i * 20, line, tag, NEON2 if i == 0 else TEXT_DIM,
                   FONT_SEC if i == 0 else FONT_XS)

    def build_keys(self):
        tag, pg = "pg_keys", "keys"
        self.panel((212, 76, 556, 644), tag, 0.6)
        self.panel((568, 76, 904, 644), tag, 2.0)
        self.T(228, 94, "HOTKEYS", tag, NEON2, FONT_SEC)
        self.T(228, 112, "global shortcuts : work while Roblox is focused", tag, TEXT_DIM, FONT_XS)
        for i, (action, label) in enumerate(HK_ACTIONS):
            y = 138 + i * 52
            self.T(232, y + 14, label, tag, TEXT, FONT)
            BindPicker(self, 380, y, tag, pg, lambda a=action: HOTKEYS[a],
                       lambda n, a=action: set_hotkey(a, n))
        NeonButton(self, (228, 520, 548, 552), "RESET HOTKEYS", self.reset_hotkeys, tag, pg)
        self.T(228, 574, "Letters, digits, F1-F20, arrows,", tag, TEXT_DIM, FONT_XS)
        self.T(228, 590, "space, shift, ctrl, alt, enter, tab.", tag, TEXT_DIM, FONT_XS)
        self.T(228, 606, "A key already in use is swapped.", tag, TEXT_DIM, FONT_XS)

        self.T(584, 94, "GAME KEYS", tag, NEON2, FONT_SEC)
        self.T(584, 112, "your Roblox keybinds : combos and builds", tag, TEXT_DIM, FONT_XS)
        self.T(584, 126, "use Z X C V F and slots 1-6 and adapt to them", tag, TEXT_DIM, FONT_XS)
        rows = [(f"Move {k.upper()}", GAME_KEYS, k) for k in "zxcvf"] + \
               [(f"Slot {n}", SLOT_KEYS, n) for n in sorted(SLOT_KEYS)]
        for i, (label, table, logical) in enumerate(rows):
            y = 150 + i * 38
            self.T(584, y + 14, label, tag, TEXT, FONT)
            BindPicker(self, 692, y, tag, pg, lambda t=table, k=logical: t[k],
                       lambda n, t=table, k=logical: set_game_key(t, k, n))
        NeonButton(self, (584, 584, 888, 616), "RESET GAME KEYS", self.reset_game_keys, tag, pg)

    def build_license(self):
        tag, pg = "pg_license", "license"
        self.panel((212, 76, 904, 300), tag, 0.3)
        self.panel((212, 312, 904, 644), tag, 1.5)
        self.T(228, 94, "LICENSE", tag, NEON2, FONT_SEC)
        self.lic_status = self.T(228, 124, "", tag, NEON, ("Segoe UI", 15, "bold"))
        self.lic_reason = self.T(228, 146, "", tag, TEXT_DIM, FONT_XS)
        self.lic_vals = []
        for i, label in enumerate(("Name", "Tier", "Expires", "Key ID", "Machine ID")):
            y = 172 + i * 24
            self.T(228, y, label, tag, TEXT_DIM, FONT_S)
            self.lic_vals.append(self.T(340, y, "-", tag, TEXT, FONT_B))
        NeonButton(self, (500, 256, 580, 280), "COPY", self.lic_copy_hwid, tag, pg)
        self.T(228, 288, "Send your Machine ID to the seller if your key must be tied to this PC.", tag,
               TEXT_DIM, FONT_XS)

        self.T(228, 330, "ACTIVATE", tag, NEON2, FONT_SEC)
        self.T(228, 348, "Paste your key, or load the key file you received.", tag, TEXT_DIM, FONT_XS)
        self.lic_entry = self.entry((228, 364, 660, 28), tag)
        NeonButton(self, (228, 406, 388, 442), "ACTIVATE", self.lic_activate, tag, pg)
        NeonButton(self, (396, 406, 556, 442), "PASTE KEY", self.lic_paste, tag, pg)
        NeonButton(self, (564, 406, 724, 442), "LOAD KEY FILE", self.lic_file, tag, pg)
        NeonButton(self, (732, 406, 888, 442), "REMOVE KEY", self.lic_remove, tag, pg)
        self.lic_msg_txt = self.T(228, 466, "", tag, NEON, FONT_S)
        for i, line in enumerate(("Keys are signed : they cannot be forged or edited.",
                                  "An expired key locks the app again automatically.",
                                  "Locked : macros, combos, recorder playback and hotkey actions do nothing.")):
            self.T(228, 510 + i * 18, line, tag, TEXT_DIM, FONT_XS)

    def build_tools(self):
        tag, pg = "pg_tools", "tools"
        self.panel((212, 76, 904, 272), tag, 0.5)
        self.panel((212, 284, 904, 644), tag, 1.7)
        self.T(228, 94, "SETTINGS", tag, NEON2, FONT_SEC)
        self.b_top2 = NeonButton(self, (228, 112, 448, 148), "STAY ON TOP : OFF", self.toggle_top, tag, pg)
        NeonButton(self, (460, 112, 680, 148), "SAVE CONFIG  (Ctrl+S)",
                   lambda: save_config(True), tag, pg)
        self.T(228, 170, "Frosted glass", tag, TEXT)
        self.frost_slider = Slider(self, 360, 640, 170, 20, 100, tag, pg, self.set_frost,
                                   on_release=self.rerender_glass)
        self.frost_txt = self.T(660, 170, "", tag, NEON, FONT_B)
        self.T(228, 196, "Start delay", tag, TEXT)
        self.delay_slider = Slider(self, 360, 640, 196, 0, 10, tag, pg, self.set_delay,
                                   on_release=self.changed)
        self.delay_txt = self.T(660, 196, "", tag, NEON, FONT_B)
        self.cfg_txt = self.T(228, 220, "", tag, TEXT_DIM, FONT_XS)
        NeonButton(self, (228, 232, 448, 260), "OPEN CONFIG FOLDER",
                   lambda: open_folder(CONFIG_PATH.parent), tag, pg)
        NeonButton(self, (460, 232, 680, 260), "OPEN MACROS FOLDER",
                   lambda: open_folder(MACROS_DIR), tag, pg)
        self.T(228, 302, "JOURNAL", tag, NEON2, FONT_SEC)
        self.journal = TextLines(self, 228, 322, 16, 19, tag)

    # ------------------------------- animations --------------------------------
    def intro(self):
        order = [("side", 0), ("top", 90), (f"pg_{self.page}", 180)]
        for tag, _ in order:
            self.cv.itemconfigure(tag, state="hidden")
        for tag, delay in order:
            self.root.after(delay, lambda t=tag: self.slide_in(t))
        self.root.after(800, self.settle)

    def settle(self):
        self.settled = True

    def slide_in(self, tag):
        self.gen[tag] = self.gen.get(tag, 0) + 1
        g = self.gen[tag]
        self.cv.move(tag, 0, 24)
        self.off[tag] = 24
        self.cv.itemconfigure(tag, state="normal")
        self.slide_step(tag, g, [6, 5, 4, 3, 2, 2, 1, 1])

    def slide_step(self, tag, g, steps):
        if self.gen.get(tag) != g or not steps:
            return
        self.cv.move(tag, 0, -steps[0])
        self.off[tag] -= steps[0]
        self.root.after(22, lambda: self.slide_step(tag, g, steps[1:]))

    def hide(self, tag):
        self.gen[tag] = self.gen.get(tag, 0) + 1
        rest = self.off.get(tag, 0)
        if rest:
            self.cv.move(tag, 0, -rest)
            self.off[tag] = 0
        self.cv.itemconfigure(tag, state="hidden")

    def show_page(self, name):
        if name == self.page:
            return
        if not licensed() and name != "license":
            log("Verrouillé : entre une clé valide pour utiliser les autres pages")
            return
        self.hide(f"pg_{self.page}")
        self.page = name
        self.slide_until = time.time() + 0.3
        self.changed()
        self.slide_in(f"pg_{name}")

    def tick(self):
        self.t += 0.033
        t = self.t
        locked = (not self.settled) or time.time() < self.slide_until
        self.cv.itemconfig(self.logo, fill=PULSE[int(t * 8) % len(PULSE)])
        for p in self.panels:
            p.tick(t, locked)
        for b in self.buttons:
            b.tick()
        for s in self.sliders:
            s.tick(locked)
        self.mlist.tick(locked)
        self.clist.tick(locked)

        if self.page == "recorder" and (REC["on"], len(REC["events"])) != self._rec_key:
            self.update_recorder()
        fade = max(0.0, min(1.0, (t - self.toast_t) / 4.0))
        self.cv.itemconfig(self.toast, fill=mix(NEON, BG, fade))

        if state["running"]:
            self.root.after(33, self.tick)

    def poll(self):
        try:
            while True:
                kind, payload = UI_Q.get_nowait()
                if kind == "log":
                    self.write_log(payload)
                elif kind == "refresh":
                    self.refresh()
                elif kind == "reload":
                    self.reload()
                elif kind == "captured":
                    self.on_captured(payload)
                elif kind == "rec_toggle":
                    self.rec_end() if REC["on"] else self.rec_begin()
        except queue.Empty:
            pass
        self.license_watch()
        if state["running"]:
            self.root.after(50, self.poll)

    # --------------------------------- affichage -------------------------------
    def write_log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        for part in textwrap.wrap(line, 96) or [line]:
            self.log_buf.append(part)
        self.journal.set(self.log_buf)
        self.cv.itemconfig(self.toast, text=msg[:110])
        self.toast_t = self.t

    def refresh(self):
        cv = self.cv
        n_armed = sum(1 for m in MACROS if m["armed"]) + (1 if JITTER["armed"] else 0)
        cv.itemconfig(self.armed_txt, text="● LOCKED" if not licensed() else f"● {n_armed} ARMED")
        cv.itemconfig(self.title, text="◆  " + PAGE_TITLE[self.page])
        for b in (self.b_top, self.b_top2):
            b.active = SETTINGS["topmost"]
            b.set_text(f"{'Stay on Top' if b is self.b_top else 'STAY ON TOP '}: "
                       f"{'ON' if SETTINGS['topmost'] else 'OFF'}")
        self.b_frost.set_text(f"Frosted: {SETTINGS['frosted']}%")
        for p, b in self.nav.items():
            b.active = p == self.page

        # --- Macros
        self.mlist.query = self.query
        self.mlist.rebuild_view()
        if self.cur not in MACROS:
            self.cur = MACROS[0] if MACROS else None
        self.mlist.refresh()
        m = self.cur
        if m:
            if self.name_entry.get() != m["name"]:
                self.name_entry.delete(0, "end")
                self.name_entry.insert(0, m["name"])
            cv.itemconfig(self.summary, text=f"{macro_summary(m)}   ~ {m['pps']} pps")
            self.b_mode.set_text(("Toggle" if m["mode"] == "toggle" else "Hold") + " ▾")
            self.hold_step.refresh()
            self.pps_slider.set(m["pps"])
            cv.itemconfig(self.pps_txt, text=f"{m['pps']} presses/sec")
            for c in self.chips:
                c.active = c.value == m["pps"]
        self.trig_picker.refresh()
        self.out_picker.refresh()

        # --- Combos
        self.clist.refresh()
        self.b_loop.active = state["loop"]
        self.b_loop.set_text(f"LOOP : {'ON' if state['loop'] else 'OFF'}  ({hk_label('loop')})")
        self.b_reload_c.set_text(f"RELOAD  ({hk_label('reload')})")
        self.b_run_c.set_text(f"RUN  ▶  ({hk_label('combo')})")
        self.b_stop_c.set_text(f"STOP  ■  ({hk_label('stop')})")
        cv.itemconfig(self.hint_next, text=f"{hk_label('next')} : next combo")
        for b in self.binders:
            b.refresh()
        self.b_m1.active = state["m1"]
        self.b_m1.set_text(f"SPAM M1 : {'ON' if state['m1'] else 'OFF'}  ({hk_label('m1')})")

        # --- Mouse Jitter
        self.b_jit.active = JITTER["armed"]
        self.b_jit.set_text(f"JITTER : {'ON' if JITTER['armed'] else 'OFF'}")
        self.jit_picker.refresh()
        self.b_jmode.set_text(("Toggle" if JITTER["mode"] == "toggle" else "Hold") + " ▾")
        self.amp_slider.set(JITTER["amp"])
        cv.itemconfig(self.amp_txt, text=f"{JITTER['amp']} px")
        self.int_slider.set(JITTER["interval"])
        cv.itemconfig(self.int_txt, text=f"{JITTER['interval']} ms")

        # --- Tools
        self.frost_slider.set(SETTINGS["frosted"])
        cv.itemconfig(self.frost_txt, text=f"{SETTINGS['frosted']} %")

        self.update_recorder(force=True)
        cv.itemconfig(self.cfg_txt, text=shorten("Config : " + str(CONFIG_PATH)))
        self.delay_slider.set(SETTINGS["start_delay"])
        n = SETTINGS["start_delay"]
        cv.itemconfig(self.delay_txt, text="none" if n == 0 else f"{n} s")
        cv.itemconfig(self.hint_delay, text="Buttons act immediately (keys go to the active window)."
                      if n == 0 else f"Buttons start after {n} s : switch to Roblox.")
        self.refresh_license()
        self.sync_ui_state()

    def update_recorder(self, force=False):
        n = len(REC["events"])
        self._rec_key = (REC["on"], n)
        self.b_rec.active = REC["on"]
        self.b_rec.set_text(f"{'■ STOP REC' if REC['on'] else '● RECORD'}  ({hk_label('record')})")
        status = "● REC" if REC["on"] else "Idle"
        self.cv.itemconfig(self.rec_status, text=f"{status}  ·  {n} events")
        lines = [f"{t:7.3f}s  {'↓' if pr else '↑'}  "
                 f"{('Mouse ' if k == 'mouse' else 'Key ') + (MOUSE_LABEL.get(nm, nm) if k == 'mouse' else nm.upper())}"
                 for t, k, nm, pr in REC["events"][-19:]]
        self.rec_lines.set(lines)

    # ----------------------------------- souris --------------------------------
    def on_motion(self, e):
        over = False
        for b in self.buttons:
            b.hovering = b.contains(e.x, e.y)
            over = over or b.hovering
        for lst in (self.mlist, self.clist):
            lst.hover = lst.row_at(e.x, e.y)
            over = over or lst.hover is not None
        over = over or any(s.hit(e.x, e.y) for s in self.sliders)
        self.cv.configure(cursor="hand2" if over else "")

    def on_leave(self, _e):
        for b in self.buttons:
            b.hovering = False
        self.mlist.hover = self.clist.hover = None

    def on_click(self, e):
        self.cv.focus_set()
        for b in self.buttons:
            if b.contains(e.x, e.y):
                b.flash = 1.0
                b.cmd()
                return
        for s in self.sliders:
            if s.hit(e.x, e.y):
                self.drag = s
                s.drag_to(e.x)
                return
        i = self.mlist.row_at(e.x, e.y)
        if i is not None:
            if self.mlist.pill_hit(e.x):
                m = self.mlist.view[i]
                m["armed"] = not m["armed"]
                if not m["armed"]:
                    stop_runner(m)
                self.changed()
            else:
                self.mlist.select(i)
                self.changed()
            return
        i = self.clist.row_at(e.x, e.y)
        if i is not None:
            self.clist.select(i)
            self.changed()

    def on_drag(self, e):
        if self.drag:
            self.drag.drag_to(e.x)

    def on_release(self, _e):
        if self.drag:
            s, self.drag = self.drag, None
            if s.on_release:
                s.on_release()

    def on_wheel(self, d):
        lst = {"macros": self.mlist, "combos": self.clist}.get(self.page)
        if lst:
            lst.wheel(d)

    # ------------------------------ capture / config ----------------------------
    def changed(self):
        """Une valeur a changé : rafraîchir et planifier la sauvegarde."""
        self.refresh()
        if not self._save_pending:
            self._save_pending = True
            self.root.after(800, self._do_save)

    def _do_save(self):
        self._save_pending = False
        save_config()

    def start_capture(self, picker):
        if self.capture_picker:
            self.capture_picker.capturing = False
        self.capture_picker = picker
        picker.capturing = True
        log("Press a key or a mouse button... (Esc to cancel)")
        self.root.after(250, self.arm_capture)
        self.refresh()

    def arm_capture(self):
        if self.capture_picker:
            CAPTURE["active"] = True

    def on_captured(self, token):
        p, self.capture_picker = self.capture_picker, None
        CAPTURE["active"] = False
        if p:
            p.capturing = False
            if token:
                p.apply(token)
                return
        self.refresh()

    # ------------------------------- page Macros --------------------------------
    def on_search(self):
        self.query = self.search.get()
        self.refresh()

    def on_rename(self):
        if self.cur:
            name = self.name_entry.get()[:40]
            if name.strip():
                self.cur["name"] = name
                self.changed()

    def new_macro_clicked(self):
        m = new_macro(len(MACROS) + 1)
        MACROS.append(m)
        self.cur = m
        self.query = ""
        self.search.delete(0, "end")
        self.changed()

    def duplicate_macro(self):
        if self.cur:
            m = sanitize_macro(plain(self.cur))
            m["name"] = (m["name"] + " copy")[:40]
            m["armed"] = False
            MACROS.insert(MACROS.index(self.cur) + 1, m)
            self.cur = m
            self.changed()

    def delete_macro(self):
        if not self.cur:
            return
        i = MACROS.index(self.cur)
        stop_runner(self.cur)
        MACROS.remove(self.cur)
        if not MACROS:
            MACROS.append(new_macro(1))
        self.cur = MACROS[min(i, len(MACROS) - 1)]
        self.changed()

    def start_all(self):
        for m in MACROS:
            m["armed"] = True
        log(f"{len(MACROS)} macro(s) armée(s)")
        self.changed()

    def stop_all_macros(self):
        for m in MACROS:
            m["armed"] = False
            stop_runner(m)
        log("Toutes les macros sont désarmées")
        self.changed()

    def start_current(self):
        if self.cur:
            m = self.cur
            self.delayed(lambda: runner_of(m).start())

    def stop_current(self):
        if self.cur:
            stop_runner(self.cur)

    def cycle_mode(self):
        if self.cur:
            self.cur["mode"] = "toggle" if self.cur["mode"] == "hold" else "hold"
            self.changed()

    def set_min_hold(self, v):
        if self.cur:
            self.cur["min_hold"] = int(v)
            self.changed()

    def set_pps(self, v):
        if self.cur:
            self.cur["pps"] = int(max(1, min(100, v)))
            self.changed()

    def set_pps_drag(self, v):
        if self.cur:
            self.cur["pps"] = int(v)
            self.cv.itemconfig(self.pps_txt, text=f"{int(v)} presses/sec")
            self.cv.itemconfig(self.summary, text=f"{macro_summary(self.cur)}   ~ {int(v)} pps")

    # ------------------------------- page Recorder ------------------------------
    def click_rec(self):
        if REC["on"]:
            self.rec_end(trim=True)
        else:
            self.delayed(lambda: self.rec_begin(mute=0.4))

    def rec_begin(self, mute=0.0):
        REC.update(on=True, t0=time.perf_counter(), events=[], mute=time.perf_counter() + mute)
        log(f"Enregistrement en cours... ({hk_label('record')} pour arrêter)")
        self.refresh()

    def rec_end(self, trim=False):
        if not REC["on"]:
            return
        REC["on"] = False
        if trim and REC["events"]:
            end = time.perf_counter() - REC["t0"]
            REC["events"] = [e for e in REC["events"]
                             if not (e[1] == "mouse" and e[2] == "left" and end - e[0] < 0.6)]
        log(f"Enregistrement terminé : {len(REC['events'])} évènement(s)")
        self.refresh()

    def rec_clear(self):
        REC["events"] = []
        self.refresh()

    def rec_play(self):
        steps, _ = events_to_steps(REC["events"])
        if not steps:
            log("Rien à rejouer : enregistre d'abord quelque chose")
            return
        self.delayed(lambda: threading.Thread(target=run_steps, args=(steps,), daemon=True).start())

    def rec_save(self):
        steps, skipped = events_to_steps(REC["events"])
        if not steps:
            log("Rien à sauvegarder : enregistre d'abord quelque chose")
            return
        name = re.sub(r"[^A-Za-z0-9 _-]", "", self.rec_name.get()).strip()[:40] or "recorded"
        try:
            MACROS_DIR.mkdir(exist_ok=True)
            data = {"name": name, "steps": [list(s) for s in steps]}
            (MACROS_DIR / f"{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        except OSError as e:
            log(f"Sauvegarde impossible : {e}")
            return
        log(f"Combo « {name} » enregistré ({len(steps)} étapes)"
            + (f", {skipped} clic(s) non gauche ignoré(s)" if skipped else ""))
        self.reload()

    # ------------------------------- page Combos --------------------------------
    def do_import(self):
        paths = filedialog.askopenfilenames(
            title="Importer des macros",
            filetypes=[("Macros", "*.json *.txt *.tgm *.ahk"), ("Tous les fichiers", "*.*")])
        added = 0
        for p in paths:
            src = Path(p)
            try:
                MACROS_DIR.mkdir(parents=True, exist_ok=True)
                dst = MACROS_DIR / src.name
                if dst.exists() and src.resolve() == dst.resolve():
                    added += 1
                    continue
                k = 2
                while dst.exists():
                    dst = MACROS_DIR / f"{src.stem} ({k}){src.suffix}"
                    k += 1
                shutil.copy2(src, dst)
                added += 1
            except OSError as e:
                log(f"Import impossible ({src.name}) : {e}")
        if added:
            log(f"{added} fichier(s) copié(s) dans {MACROS_DIR}")
            self.reload()

    def reload(self):
        if state["busy"]:
            log("Combo en cours : recharge impossible pour l'instant")
            return
        rebuild_combos()
        self.refresh()

    def delayed(self, fn):
        sec = int(SETTINGS.get("start_delay", 0))
        if sec <= 0:
            fn()                                  # aucune attente : l'action part immédiatement
            return
        log(f"Démarrage dans {sec} s... passe sur Roblox")
        self.root.after(sec * 1000, fn)

    def click_run(self):
        self.delayed(lambda: threading.Thread(target=combo_once, daemon=True).start())

    def click_loop(self):
        toggle_loop() if state["loop"] else self.delayed(toggle_loop)

    def click_m1(self):
        toggle_m1() if state["m1"] else self.delayed(toggle_m1)

    # ------------------------------ page Mouse Jitter ---------------------------
    def toggle_jitter(self):
        JITTER["armed"] = not JITTER["armed"]
        if not JITTER["armed"]:
            stop_runner(JITTER)
        self.changed()

    def cycle_jmode(self):
        JITTER["mode"] = "toggle" if JITTER["mode"] == "hold" else "hold"
        self.changed()

    def set_amp(self, v):
        JITTER["amp"] = int(v)
        self.cv.itemconfig(self.amp_txt, text=f"{int(v)} px")

    def set_interval(self, v):
        JITTER["interval"] = int(v)
        self.cv.itemconfig(self.int_txt, text=f"{int(v)} ms")

    # --------------------------------- Tools -------------------------------------
    # ------------------------------- page License --------------------------------
    def refresh_license(self):
        cv = self.cv
        info = LICENSE["info"] if LICENSE["valid"] else None
        if not LICENSE["enabled"]:
            status, colour, sub = "● LICENSE SYSTEM OFF", TEXT_DIM, "MACRO  ·  v1.0"
            reason = "No public key found in assets/ : the app runs unlocked (see LISEZMOI-licences.md)."
        elif LICENSE["valid"]:
            status, colour = f"● LICENSED · {info['tier'].upper()}", NEON
            sub, reason = f"LICENSED  ·  {info['tier'].upper()}", ""
        else:
            status, colour, sub = "● LOCKED", "#ff5c8a", "LOCKED"
            reason = f"Reason : {LICENSE['reason']}"
        cv.itemconfig(self.lic_status, text=status, fill=colour)
        cv.itemconfig(self.lic_reason, text=reason)
        cv.itemconfig(self.logo_sub, text=sub)
        vals = ["-", "-", "-", "-"]
        if info:
            exp = info["expires"]
            vals = [info["name"] or "-", info["tier"].upper(),
                    f"{exp.isoformat()}  ({(exp - date.today()).days} days left)" if exp else "Lifetime",
                    info["key_id"].upper() + ("  ·  bound to this PC" if info["hwid"] else "")]
        vals.append(lic.format_hwid(LICENSE["hwid"]) if LICENSE["hwid"] else "-")
        for tid, v in zip(self.lic_vals, vals):
            cv.itemconfig(tid, text=v)

    def set_lic_msg(self, text, bad=False):
        self.cv.itemconfig(self.lic_msg_txt, text=text, fill="#ff5c8a" if bad else NEON)

    def license_watch(self):
        """Revérifie l'expiration chaque minute : une clé qui expire verrouille l'appli en direct."""
        now = time.time()
        if now - self._lic_t < 60:
            return
        self._lic_t = now
        if LICENSE["enabled"] and LICENSE["valid"]:
            check_stored_license()
            if not LICENSE["valid"]:
                stop_all()
                log(f"Licence invalide : {LICENSE['reason']}")
                self.show_page("license")
                self.refresh()

    def lic_activate(self, text=None):
        text = self.lic_entry.get() if text is None else text
        if not LICENSE["enabled"]:
            self.set_lic_msg("License system is off : nothing to activate.", bad=True)
            return
        if not re.sub(r"\s+", "", str(text)):
            self.set_lic_msg("Paste a key first.", bad=True)
            return
        ok, msg, _ = check_license_text(text)
        if not ok:
            self.set_lic_msg(f"Key refused : {msg}", bad=True)
            log(f"Clé refusée : {msg}")
            return
        try:
            save_license(text)
        except OSError as e:
            self.set_lic_msg(f"Cannot save the key : {e}", bad=True)
            return
        check_stored_license()
        self.lic_entry.delete(0, "end")
        self.set_lic_msg("Key accepted. Welcome !")
        log("Licence activée")
        self.refresh()

    def lic_paste(self):
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            self.set_lic_msg("The clipboard is empty.", bad=True)
            return
        self.lic_entry.delete(0, "end")
        self.lic_entry.insert(0, text.strip()[:600])
        self.lic_activate(text)

    def lic_file(self):
        path = filedialog.askopenfilename(
            title="Load a key file",
            filetypes=[("Key files", "*.key *.txt *.sedixkey"), ("All files", "*.*")])
        if not path:
            return
        try:
            if Path(path).stat().st_size > 4096:
                raise OSError("file too big")
            self.lic_activate(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            self.set_lic_msg(f"Cannot read this file : {e}", bad=True)

    def lic_remove(self):
        remove_license()
        check_stored_license()
        if LICENSE["enabled"]:
            stop_all()
            self.set_lic_msg("Key removed.")
            log("Licence supprimée")
            self.show_page("license")
        self.refresh()

    def lic_copy_hwid(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(lic.format_hwid(LICENSE["hwid"]))
        self.set_lic_msg("Machine ID copied to the clipboard.")

    def reset_hotkeys(self):
        HOTKEYS.clear()
        HOTKEYS.update(DEFAULT_HOTKEYS)
        rebuild_hotkeys()
        log("Raccourcis remis par défaut")
        self.changed()

    def reset_game_keys(self):
        for table in (GAME_KEYS, SLOT_KEYS):
            for k in table:
                table[k] = k
        log("Touches de jeu remises par défaut")
        self.changed()

    def toggle_top(self):
        SETTINGS["topmost"] = not SETTINGS["topmost"]
        self.root.attributes("-topmost", SETTINGS["topmost"])
        self.changed()

    def set_delay(self, v):
        SETTINGS["start_delay"] = int(v)
        self.cv.itemconfig(self.delay_txt, text="none" if int(v) == 0 else f"{int(v)} s")

    def set_frost(self, v):
        SETTINGS["frosted"] = int(v)
        self.cv.itemconfig(self.frost_txt, text=f"{int(v)} %")

    def cycle_frost(self):
        cur = SETTINGS["frosted"]
        later = [v for v in FROST_STEPS if v < cur]
        SETTINGS["frosted"] = later[0] if later else FROST_STEPS[0]
        self.rerender_glass()

    def rerender_glass(self):
        for p in self.panels:
            p.set_alpha()
        self.changed()

    def close(self):
        state.update(running=False, loop=False, m1=False, abort=True)
        CAPTURE["active"] = False
        stop_all_runners()
        self.sync_ui_state()
        save_config()
        self.root.destroy()


def main():
    global kb, ms, MACROS_DIR
    kb = keyboard.Controller()
    ms = mouse.Controller()

    extra_paths.extend(Path(a) for a in sys.argv[1:])
    if not writable_dir(MACROS_DIR):                    # ex. exe dans un dossier protégé
        MACROS_DIR = CONFIG_DIR / "macros"
    seed_user_files()
    MACROS_DIR.mkdir(parents=True, exist_ok=True)
    load_config()
    init_license()

    root = tk.Tk()
    rebuild_combos()
    if UI_STATE["combo"] in combo_names:
        state["index"] = combo_names.index(UI_STATE["combo"])
    SedixApp(root)
    log(f"{APP_NAME} prêt")

    threading.Thread(target=loop_worker, daemon=True).start()
    threading.Thread(target=m1_worker, daemon=True).start()
    kl = keyboard.Listener(on_press=on_press, on_release=on_release)
    ml = mouse.Listener(on_click=on_click)
    kl.start()
    ml.start()

    root.mainloop()
    state["running"] = False
    kl.stop()
    ml.stop()


if __name__ == "__main__":
    main()

