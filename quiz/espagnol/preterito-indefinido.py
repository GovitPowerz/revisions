# Builds preterito-indefinido.json, the question pool of the pretérito indefinido quiz.
# The app draws 20 questions from it at each run (see "tirage").
# Edit this script and rerun it, never the JSON:
#   uv run python quiz/espagnol/preterito-indefinido.py
import json
import random
from pathlib import Path

OUT = Path(__file__).with_suffix(".json")
rng = random.Random(2026)

AR = ["é", "aste", "ó", "amos", "asteis", "aron"]
ERIR = ["í", "iste", "ió", "imos", "isteis", "ieron"]
STRONG = ["e", "iste", "o", "imos", "isteis", "ieron"]
JOTA = ["e", "iste", "o", "imos", "isteis", "eron"]

LABEL = ["yo", "tú", "él / ella / usted", "nosotros", "vosotros", "ellos / ellas / ustedes"]
ROLE = [
    "1<sup>re</sup> personne du singulier", "2<sup>e</sup> personne du singulier",
    "3<sup>e</sup> personne du singulier", "1<sup>re</sup> personne du pluriel",
    "2<sup>e</sup> personne du pluriel", "3<sup>e</sup> personne du pluriel",
]
PRONOUNS = [["yo"], ["tú"], ["él", "ella", "usted"], ["nosotros"], ["vosotros"], ["ellos", "ellas", "ustedes"]]
SUBJECTS = [["yo"], ["tú"], ["mi hermano", "Lucía", "usted", "mi vecina", "Pablo"], ["nosotros"],
            ["vosotros"], ["mis padres", "Ana y Pablo", "ustedes", "mis primos", "los alumnos"]]
# Person most often confused with each person, then the others, as a fallback distractor
NEAR = [[2, 1, 3], [4, 0, 2], [0, 5, 1], [4, 5, 0], [1, 3, 5], [3, 2, 4]]

REG_CAT = "Verbes réguliers"
STRONG_CAT = "Radical irrégulier"
VOCAL_CAT = "Changement vocalique"
JOTA_CAT = "Radical en -j-"
TOTAL_CAT = "Totalement irréguliers"
TIRAGE = {REG_CAT: 4, STRONG_CAT: 5, VOCAL_CAT: 4, JOTA_CAT: 3, TOTAL_CAT: 4}

S_FINAL = "pas de -s final avec tú au pretérito indefinido"
TO_AR = "terminaison des verbes en -ar"
TO_ERIR = "terminaison des verbes en -er/-ir"
PRESENT = "présent"
ERON = "-eron est réservé aux radicaux en -j- (dijeron)"
STRONG_ACC = "accent en trop, car les verbes à radical irrégulier n'en prennent jamais"
MONO = "accent en trop, car un mot d'une seule syllabe n'en prend pas"
IMPARFAIT = "imparfait"


def of(p):
    return f"forme de {LABEL[p]}"


def regular(inf):
    return [inf[:-2] + e for e in (AR if inf.endswith("ar") else ERIR)]


def present_nosotros(inf):
    return inf[:-2] + {"ar": "amos", "er": "emos", "ir": "imos"}[inf[-2:]]


def regularized(inf, p):
    form = regular(inf)[p]
    reason = "radical de l'infinitif avec une terminaison régulière"
    if p == 3 and form == present_nosotros(inf):
        reason += " (c'est aussi le présent)"
    return form, reason


# ------------------------------------------------------------- conjugation classes
# Each returns (forms, rule, candidates) where candidates[p] lists (wrong form, reason)
# in order of preference.

def reg_class(inf):
    s, c = inf[:-2], inf[-2:]
    f = regular(inf)
    if c == "ar":
        rule = (f"<b>{inf}</b> est un verbe régulier en -ar : radical {s}- + "
                "-é, -aste, -ó, -amos, -asteis, -aron.")
        cands = [
            [(s + "o", "présent (sans accent)"), (s + "í", TO_ERIR), (s + "ó", of(2))],
            [(s + "astes", S_FINAL), (s + "iste", TO_ERIR), (s + "asteis", of(4))],
            [(s + "o", "présent avec yo (sans accent)"), (s + "ió", TO_ERIR), (s + "é", of(0))],
            [(s + "imos", TO_ERIR), (s + "asteis", of(4)), (s + "aron", of(5))],
            [(s + "isteis", TO_ERIR), (s + "aste", of(1)), (s + "áis", PRESENT)],
            [(s + "ieron", TO_ERIR), (s + "arón", "accent en trop, cette terminaison n'en prend jamais"),
             (s + "amos", of(3))],
        ]
    else:
        rule = (f"<b>{inf}</b> est un verbe régulier en -{c} : radical {s}- + "
                "-í, -iste, -ió, -imos, -isteis, -ieron (les verbes en -er et en -ir ont les mêmes terminaisons).")
        cands = [
            [(s + "é", TO_AR), (s + "o", PRESENT), (s + "ió", of(2))],
            [(s + "istes", S_FINAL), (s + "aste", TO_AR), (s + "isteis", of(4))],
            [(s + "io", "il manque l'accent sur le o final"), (s + "ó", TO_AR), (s + "í", of(0))],
            [(s + "emos", PRESENT), (s + "amos", TO_AR), (s + "isteis", of(4))] if c == "er"
            else [(s + "amos", TO_AR), (s + "isteis", of(4)), (s + "ieron", of(5))],
            [(s + "asteis", TO_AR), (s + "iste", of(1)), (s + ("éis" if c == "er" else "ís"), PRESENT)],
            [(s + "eron", ERON), (s + "aron", TO_AR), (s + "imos", of(3))],
        ]
    return f, rule, cands


STRONG_VERBS = [
    ("estar", "estuv"), ("tener", "tuv"), ("andar", "anduv"), ("poder", "pud"), ("poner", "pus"),
    ("saber", "sup"), ("venir", "vin"), ("querer", "quis"), ("hacer", "hic"),
]
NEIGHBOURS = {
    "poder": ("poner", [f"pus{e}" for e in STRONG]),
    "poner": ("poder", [f"pud{e}" for e in STRONG]),
    "venir": ("ver", ["vi", "viste", "vio", "vimos", "visteis", "vieron"]),
}


def strong_class(inf, stem):
    f = [stem + e for e in STRONG]
    if inf == "hacer":
        f[2] = "hizo"
    rule = (f"<b>{inf}</b> change de radical au pretérito indefinido : <b>{stem}-</b>, avec les terminaisons "
            "-e, -iste, -o, -imos, -isteis, -ieron, toujours sans accent.")
    if inf == "hacer":
        rule += " À la 3<sup>e</sup> personne du singulier, le c devient z devant o : <b>hizo</b>."
    nb = NEIGHBOURS.get(inf)

    def near(p, fallback):
        return (nb[1][p], f"pretérito de {nb[0]}") if nb else fallback

    cands = [
        [regularized(inf, 0), (stem + "é", STRONG_ACC), near(0, (f[2], of(2)))],
        [(stem + "istes", S_FINAL), regularized(inf, 1), near(1, (f[4], of(4)))],
        [("hico", "devant o, le c de hic- devient z"), regularized(inf, 2), (f[0], of(0))] if inf == "hacer"
        else [(stem + "ó", STRONG_ACC), regularized(inf, 2), near(2, (f[0], of(0)))],
        [regularized(inf, 3), near(3, (f[4], of(4))), (f[5], of(5))],
        [regularized(inf, 4), (f[1], of(1)), near(4, (f[3], of(3)))],
        [(stem + "eron", ERON), regularized(inf, 5), near(5, (f[3], of(3)))],
    ]
    return f, rule, cands


# infinitive, stem, changed stem, present yo (diphthong), vowel change
VOCAL_VERBS = [
    ("dormir", "dorm", "durm", "duermo", ("o", "u")),
    ("pedir", "ped", "pid", None, ("e", "i")),
    ("sentir", "sent", "sint", "siento", ("e", "i")),
    ("preferir", "prefer", "prefir", "prefiero", ("e", "i")),
    ("seguir", "segu", "sigu", None, ("e", "i")),
]


def vocal_class(inf, base, alt, pres, change):
    a, b = change
    f = [(alt if p in (2, 5) else base) + ERIR[p] for p in range(6)]
    rule = (f"<b>{inf}</b> se conjugue comme un verbe régulier en -ir, sauf aux 3<sup>es</sup> personnes "
            f"(singulier et pluriel), où le {a} du radical devient {b} : {f[2]}, {f[5]}.")
    over = f"le changement {a} → {b} ne touche que les 3<sup>es</sup> personnes"
    miss = f"il manque le changement {a} → {b} de la 3<sup>e</sup> personne"
    diph = pres[:-1] if pres else None
    diph_reason = f"diphtongue du présent ({pres})"
    cands = [
        [(alt + "í", over), (base + "é", TO_AR), (f[2], of(2))],
        [(alt + "iste", over), (base + "istes", S_FINAL), (f[4], of(4))],
        [(base + "ió", miss), (diph + "ió", diph_reason) if diph else (alt + "io", "il manque l'accent sur le o final"),
         (f[0], of(0))],
        [(alt + "imos", over), (f[4], of(4)), (f[5], of(5))],
        [(alt + "isteis", over), (f[1], of(1)), (f[3], of(3))],
        [(base + "ieron", miss), (diph + "ieron", diph_reason) if diph else (alt + "eron", ERON), (f[3], of(3))],
    ]
    return f, rule, cands


# infinitive, stem, present nosotros
JOTA_VERBS = [
    ("decir", "dij", "decimos"), ("traer", "traj", "traemos"),
    ("conducir", "conduj", "conducimos"), ("producir", "produj", "producimos"),
]


def jota_class(inf, stem, pres_nos):
    f = [stem + e for e in JOTA]
    rule = (f"<b>{inf}</b> prend le radical <b>{stem}-</b> avec les terminaisons -e, -iste, -o, -imos, -isteis, "
            "-eron, sans accent : après le j, la 3<sup>e</sup> personne du pluriel est en -eron, pas en -ieron.")
    has_reg = inf != "traer"
    cands = [
        [(stem + "é", STRONG_ACC), regularized(inf, 0) if has_reg else (f[1], of(1)), (f[2], of(2))],
        [(stem + "istes", S_FINAL), regularized(inf, 1) if has_reg else (f[0], of(0)), (f[4], of(4))],
        [(stem + "ó", STRONG_ACC), regularized(inf, 2) if has_reg else (stem + "ió", "terminaison -ió des verbes réguliers"),
         (f[0], of(0))],
        [(pres_nos, PRESENT), (f[4], of(4)), (f[5], of(5))],
        [regularized(inf, 4) if has_reg else (f[5], of(5)), (f[1], of(1)), (f[3], of(3))],
        [(stem + "ieron", "après le j, on écrit -eron et non -ieron"),
         regularized(inf, 5) if has_reg else ("traeron", "il manque le radical traj-"), (f[3], of(3))],
    ]
    return f, rule, cands


SER_IR = ["fui", "fuiste", "fue", "fuimos", "fuisteis", "fueron"]
NOT_FUI = "cette forme n'existe pas, le radical est fui- ou fue-"


def ser_ir_class():
    f = SER_IR
    rule = ("<b>Ser</b> et <b>ir</b> ont les mêmes formes au pretérito indefinido, sans aucun accent : "
            "fui, fuiste, fue, fuimos, fuisteis, fueron. Seul le contexte dit s'il s'agit de ser ou de ir.")
    cands = [
        [("fuí", MONO), (f[2], of(2)), (f[1], of(1))],
        [("fuistes", S_FINAL), (f[4], of(4)), (f[3], of(3))],
        [("fué", MONO), (f[0], of(0)), (f[5], of(5))],
        [("fuemos", NOT_FUI), (f[4], of(4)), (f[5], of(5))],
        [(f[1], of(1)), ("fuesteis", NOT_FUI), (f[5], of(5))],
        [("fuieron", NOT_FUI), (f[3], of(3)), (f[4], of(4))],
    ]
    return f, rule, cands


def dar_class():
    f = ["di", "diste", "dio", "dimos", "disteis", "dieron"]
    rule = ("<b>dar</b> est un verbe en -ar, mais au pretérito indefinido il prend les terminaisons des verbes "
            "en -er/-ir, sans accent : di, diste, dio, dimos, disteis, dieron.")
    dar_ar = "terminaison des verbes en -ar, alors que dar se conjugue comme un verbe en -er/-ir"
    cands = [
        [("dí", MONO), ("dé", dar_ar), (f[2], of(2))],
        [("daste", dar_ar), ("distes", S_FINAL), (f[4], of(4))],
        [("dió", MONO), ("daba", IMPARFAIT), (f[0], of(0))],
        [("damos", dar_ar + " (c'est aussi le présent)"), (f[4], of(4)), (f[5], of(5))],
        [("dasteis", dar_ar), (f[1], of(1)), (f[3], of(3))],
        [("daron", dar_ar), (f[3], of(3)), ("daban", IMPARFAIT)],
    ]
    return f, rule, cands


def ver_class():
    f = ["vi", "viste", "vio", "vimos", "visteis", "vieron"]
    rule = ("<b>ver</b> prend les terminaisons des verbes en -er/-ir sur le radical v-, sans accent : "
            "vi, viste, vio, vimos, visteis, vieron. À ne pas confondre avec venir (vine, vino…).")
    venir = "pretérito de venir"
    cands = [
        [("ví", MONO), ("vine", venir), (f[2], of(2))],
        [("vistes", S_FINAL), ("viniste", venir), (f[4], of(4))],
        [("vió", MONO), ("vino", venir), (f[0], of(0))],
        [("vinimos", venir), (f[4], of(4)), (f[5], of(5))],
        [("vinisteis", venir), (f[1], of(1)), (f[3], of(3))],
        [("vinieron", venir), (f[3], of(3)), ("veron", ERON)],
    ]
    return f, rule, cands


# ------------------------------------------------------------- sentence frames
FRAMES = {
    "hablar": "Ayer, {s} {v} con el director del instituto.",
    "trabajar": "El verano pasado, {s} {v} en una granja.",
    "viajar": "Hace dos años, {s} {v} a México en avión.",
    "comprar": "El sábado pasado, {s} {v} pan en la panadería.",
    "escuchar": "Anoche, {s} {v} la radio hasta las doce.",
    "comer": "El domingo pasado, {s} {v} paella en Valencia.",
    "aprender": "El año pasado, {s} {v} a nadar en el lago.",
    "beber": "Ayer, {s} {v} un zumo de naranja.",
    "vivir": "De 2015 a 2018, {s} {v} en Sevilla.",
    "escribir": "La semana pasada, {s} {v} una carta a los abuelos.",
    "estar": "El año pasado, {s} {v} tres meses en Argentina.",
    "tener": "Aquella noche, {s} {v} miedo de salir.",
    "andar": "El domingo, {s} {v} por la playa durante horas.",
    "poder": "Anoche, {s} no {v} dormir.",
    "poner": "Ayer, {s} {v} la mesa para la cena.",
    "saber": "Al final, {s} {v} la verdad.",
    "venir": "El sábado, {s} {v} a la fiesta de cumpleaños.",
    "querer": "Aquel día, {s} no {v} salir de casa.",
    "hacer": "Ayer, {s} {v} los deberes en la biblioteca.",
    "dormir": "Anoche, {s} {v} muy mal.",
    "pedir": "Después del accidente, {s} {v} ayuda a la policía.",
    "sentir": "Durante la excursión, {s} {v} mucho frío.",
    "preferir": "Al final, {s} {v} el tren al avión.",
    "seguir": "Ayer, {s} {v} los consejos del médico.",
    "decir": "En el juicio, {s} {v} la verdad.",
    "traer": "El sábado, {s} {v} un pastel a la fiesta.",
    "conducir": "El verano pasado, {s} {v} hasta Madrid sin parar.",
    "producir": "En 2020, {s} {v} un documental sobre la guerra.",
    "ser": ("Aquel día, {s} {v} muy amable con todos.", "Aquel día, {s} {v} muy amables con todos."),
    "ir": "El sábado pasado, {s} {v} al cine con unos amigos.",
    "dar": "Ayer, {s} {v} un paseo por el parque.",
    "ver": "Anoche, {s} {v} una película de miedo.",
}

# ------------------------------------------------------------- question builders
questions = []
form_count = 0


def add(cat, group, question, right, wrong, explication, indice=None):
    q = {"categorie": cat, "groupe": group, "question": question,
         "reponses": [right] + [w for w, _ in wrong], "explication": explication}
    if indice:
        q["indice"] = indice
    questions.append(q)


def choose(right, cands, forms, p):
    out = []
    for w, r in cands[p] + [(forms[q], of(q)) for q in NEAR[p]]:
        if w != right and w not in [x for x, _ in out]:
            out.append((w, r))
    return out[:3]


def explain(rule, who, right, wrong, extra=""):
    return " ".join([rule, f"Avec {who} : <b>{right}</b>.{extra}"] + [f"« {w} » : {r}." for w, r in wrong])


def form_question(cat, group, inf, inf_html, forms, rule, cands, p, cue):
    global form_count
    pron = rng.choice(PRONOUNS[p])
    who = pron + (f" ({ROLE[p]})" if pron in ("usted", "ustedes") else "")
    wrong = choose(forms[p], cands, forms, p)
    extra = same_as_present(inf, p)
    indice = None
    if pron in ("usted", "ustedes"):
        indice = f"« {pron} » se conjugue à la {ROLE[p]}."
    elif form_count % 3 == 0:
        indice = cue
    form_count += 1
    add(cat, group, f"Quelle est la forme de {inf_html} avec <b>{pron}</b> au pretérito indefinido ?",
        forms[p], wrong, explain(rule, who, forms[p], wrong, extra), indice)


def sentence_question(cat, group, inf, forms, rule, cands, p):
    subj = rng.choice(SUBJECTS[p])
    frame = FRAMES[inf]
    if isinstance(frame, tuple):
        frame = frame[1 if p >= 3 else 0]
    text = frame.format(s=subj, v=f"<b>____</b> ({inf})")
    third = p in (2, 5)
    who = f"« {subj} » ({ROLE[p]})" if third else subj
    wrong = choose(forms[p], cands, forms, p)
    indice = f"« {subj} » se conjugue à la {ROLE[p]}." if third else None
    add(cat, group, f"Complète au pretérito indefinido : « {text} »",
        forms[p], wrong, explain(rule, who, forms[p], wrong, same_as_present(inf, p)), indice)


def same_as_present(inf, p):
    if p == 3 and (inf.endswith("ar") or inf.endswith("ir")) and inf in REG_AR + REG_ERIR:
        return " C'est la même forme qu'au présent : le contexte indique le temps."
    return ""


def radical_question(cat, inf, right, wrong, forms):
    explication = (f"Au pretérito indefinido, {inf} prend le radical <b>{right}</b> : {', '.join(forms)}. "
                   + " ".join(f"« {w} » : {r}." for w, r in wrong))
    add(cat, inf, f"Quel radical prend <b>{inf}</b> au pretérito indefinido ?",
        right, wrong, explication)


def rule_question(cat, group, question, reponses, explication, indice=None):
    q = {"categorie": cat, "groupe": group, "question": question, "reponses": reponses, "explication": explication}
    if indice:
        q["indice"] = indice
    questions.append(q)


# ------------------------------------------------------------- 1. regular verbs
REG_AR = ["hablar", "trabajar", "viajar", "comprar", "escuchar"]
REG_ERIR = ["comer", "aprender", "beber", "vivir", "escribir"]

for conj, verbs, model in (("ar", REG_AR, "hablar"), ("er/-ir", REG_ERIR, "comer")):
    key = "ar" if conj == "ar" else "erir"
    ends = AR if conj == "ar" else ERIR
    _, _, cands = reg_class("-" + ("ar" if conj == "ar" else "er"))
    ending_forms = ["-" + e for e in ends]
    table = ", ".join(ending_forms)
    for p in range(6):
        wrong = choose(ending_forms[p], cands, ending_forms, p)
        add(REG_CAT, f"reg-{key}-{p}",
            f"Quelle est la terminaison de <b>{LABEL[p]}</b> au pretérito indefinido pour un verbe régulier en <b>-{conj}</b> ?",
            ending_forms[p], wrong,
            explain(f"Verbes réguliers en -{conj} : {table}.", LABEL[p], ending_forms[p], wrong,
                    f" Exemple : {regular(model)[p]}."))
    for vi, inf in enumerate(verbs):
        forms, rule, cands = reg_class(inf)
        for p in range(6):
            if (vi + p) % 2 == 0:
                form_question(REG_CAT, f"reg-{key}-{p}", inf, f"<b>{inf}</b>", forms, rule, cands, p,
                              f"{inf} est un verbe régulier en -{inf[-2:]}.")
            else:
                sentence_question(REG_CAT, f"reg-{key}-{p}", inf, forms, rule, cands, p)

G = "regles-reguliers"
rule_question(REG_CAT, G,
    "À quelle personne un verbe régulier en -ar a-t-il la même forme au présent et au pretérito indefinido ?",
    ["nosotros (hablamos)", "yo (hablo)", "él (habla)", "vosotros (habláis)"],
    "Avec nosotros, les verbes en -ar et en -ir ont la même forme aux deux temps : hablamos, vivimos. "
    "Seul le contexte (ayer, el año pasado…) indique le pretérito. Pour les verbes en -er, les formes diffèrent : "
    "comemos (présent), comimos (pretérito). Avec yo et él, l'accent fait la différence : hablo (présent), "
    "hablé et habló (pretérito) ; avec vosotros, habláis (présent) devient hablasteis.")
rule_question(REG_CAT, G,
    "Quelle est la différence entre « hablo » et « habló » ?",
    ["hablo : je parle ; habló : il a parlé", "hablo : il a parlé ; habló : je parle",
     "hablo : je parlais ; habló : il parlait", "Aucune : l'accent est facultatif"],
    "L'accent change le sens : hablo est le présent avec yo (je parle) ; habló est le pretérito indefinido "
    "avec él, ella ou usted (il a parlé, elle a parlé). C'est pourquoi l'accent des terminaisons -é, -ó, -í, -ió "
    "est obligatoire. L'imparfait serait hablaba.",
    "Cherche le temps de chaque forme : l'une est au présent, l'autre au passé.")
rule_question(REG_CAT, G,
    "Que peut-on dire des terminaisons du pretérito indefinido des verbes en -er et en -ir ?",
    ["Elles sont identiques : -í, -iste, -ió, -imos, -isteis, -ieron",
     "Elles diffèrent avec nosotros : -emos pour -er, -imos pour -ir",
     "Elles diffèrent avec ellos : -eron pour -er, -ieron pour -ir",
     "Elles sont identiques à celles des verbes en -ar"],
    "Les verbes en -er et en -ir ont exactement les mêmes terminaisons au pretérito indefinido : comí, viví ; "
    "comimos, vivimos ; comieron, vivieron. La différence -emos / -imos n'existe qu'au présent (comemos, vivimos). "
    "-eron sans i est réservé aux radicaux en -j- (dijeron).")
rule_question(REG_CAT, G,
    "Avec quelles personnes un verbe régulier prend-il un accent écrit au pretérito indefinido ?",
    ["Avec yo et avec él / ella / usted", "Avec toutes les personnes du singulier",
     "Seulement avec yo", "Avec nosotros et vosotros"],
    "Seules la 1<sup>re</sup> et la 3<sup>e</sup> personne du singulier portent un accent : hablé, habló ; comí, "
    "comió ; viví, vivió. Les autres terminaisons n'en ont pas : hablaste, hablamos, hablasteis, hablaron. "
    "Le -s de tú n'existe pas non plus : on écrit hablaste, jamais « hablastes ».")

# ------------------------------------------------------------- 2. irregular stems
RADICALS = {
    "estar": ["estuv-", [("est-", "radical de l'infinitif"), ("estab-", "radical de l'imparfait (estaba)"),
                         ("tuv-", "radical de tener")]],
    "tener": ["tuv-", [("ten-", "radical de l'infinitif"), ("teng-", "radical du présent (tengo)"),
                       ("tien-", "radical du présent (tienes)")]],
    "andar": ["anduv-", [("and-", "radical de l'infinitif"), ("andu-", "il manque le v : anduv-"),
                         ("anduj-", "-uj- est le radical de conducir et producir, pas de andar")]],
    "poder": ["pud-", [("pod-", "radical de l'infinitif"), ("pus-", "radical de poner"),
                       ("pued-", "radical du présent (puedo)")]],
    "poner": ["pus-", [("pon-", "radical de l'infinitif"), ("pud-", "radical de poder"),
                       ("pong-", "radical du présent (pongo)")]],
    "saber": ["sup-", [("sab-", "radical de l'infinitif"), ("sep-", "radical du subjonctif (sepa)"),
                       ("sub-", "radical de subir")]],
    "venir": ["vin-", [("ven-", "radical de l'infinitif"), ("vi-", "radical de ver (vi, vio)"),
                       ("vien-", "radical du présent (vienes)")]],
    "querer": ["quis-", [("quer-", "radical de l'infinitif"), ("quier-", "radical du présent (quiero)"),
                         ("quij-", "le radical en -j- est celui de decir, traer, conducir, producir")]],
}

for inf, stem in STRONG_VERBS:
    forms, rule, cands = strong_class(inf, stem)
    cue = f"{inf} fait partie des verbes qui changent de radical au pretérito indefinido."
    for p in range(6):
        form_question(STRONG_CAT, inf, inf, f"<b>{inf}</b>", forms, rule, cands, p, cue)
        sentence_question(STRONG_CAT, inf, inf, forms, rule, cands, p)
    if inf == "hacer":
        add(STRONG_CAT, inf, "Quel radical prend <b>hacer</b> au pretérito indefinido ?",
            "hic-, mais hiz- devant o (hizo)",
            [("hiz- à toutes les personnes", "unused"),
             ("hac-, comme à l'infinitif", "radical de l'infinitif"),
             ("hag-, comme au présent (hago)", "radical du présent")],
            "Au pretérito indefinido, hacer prend le radical <b>hic-</b> : hice, hiciste, hizo, hicimos, hicisteis, "
            "hicieron. Devant o, le c se prononcerait comme un k : on écrit donc hizo, avec un z, pour garder "
            "le son de hice. "
            "« hiz- à toutes les personnes » : on écrit hice, hicimos. « hac- » : radical de l'infinitif. "
            "« hag- » : radical du présent (hago).")
    else:
        right, wrong = RADICALS[inf]
        radical_question(STRONG_CAT, inf, right, wrong, forms)

G = "regles-radical"
STRONG_ENDINGS = ["-" + e for e in STRONG]
STRONG_ENDING_CANDS = [
    [("-é", STRONG_ACC), ("-í", TO_ERIR), ("-o", of(2))],
    [("-istes", S_FINAL), ("-aste", TO_AR), ("-isteis", of(4))],
    [("-ó", STRONG_ACC), ("-ió", "terminaison des verbes réguliers en -er/-ir"), ("-e", of(0))],
    [("-emos", "terminaison du présent des verbes en -er"), ("-amos", TO_AR), ("-isteis", of(4))],
    [("-asteis", TO_AR), ("-iste", of(1)), ("-ísteis", STRONG_ACC)],
    [("-eron", ERON), ("-aron", TO_AR), ("-imos", of(3))],
]
for p in range(6):
    wrong = choose(STRONG_ENDINGS[p], STRONG_ENDING_CANDS, STRONG_ENDINGS, p)
    add(STRONG_CAT, G,
        f"Avec un verbe à radical irrégulier (estuv-, tuv-, pud-…), quelle est la terminaison de <b>{LABEL[p]}</b> ?",
        STRONG_ENDINGS[p], wrong,
        explain("Les verbes à radical irrégulier prennent -e, -iste, -o, -imos, -isteis, -ieron, sans accent.",
                LABEL[p], STRONG_ENDINGS[p], wrong, f" Exemple : tuv{STRONG[p]}."))
rule_question(STRONG_CAT, G,
    "Pourquoi écrit-on « tuve » et « tuvo » sans accent, alors qu'on écrit « comí » et « comió » ?",
    ["Leur accent tonique tombe sur le radical : TU-ve, TU-vo", "Ce sont des formes du présent",
     "L'accent ne se met qu'avec les verbes en -ar", "L'accent est facultatif à l'écrit"],
    "Les verbes à radical irrégulier sont accentués à l'oral sur le radical (TU-ve, PU-do, HI-zo), pas sur la "
    "terminaison : leurs terminaisons -e et -o n'ont donc pas d'accent écrit. Les verbes réguliers, eux, sont "
    "accentués sur la terminaison (co-MÍ, co-MIÓ, ha-BLÉ). L'accent n'est jamais facultatif en espagnol.")
rule_question(STRONG_CAT, G,
    "Quel point commun ont estar, tener et andar au pretérito indefinido ?",
    ["Leur radical se termine par -uv- : estuv-, tuv-, anduv-", "Ils gardent le radical de l'infinitif",
     "Ils prennent un accent avec yo et avec él", "Ils prennent -eron avec ellos"],
    "Estar, tener et andar forment leur radical en -uv- : estuve, tuve, anduve. Ils gardent les terminaisons sans "
    "accent des verbes à radical irrégulier, avec -ieron à la 3<sup>e</sup> personne du pluriel : estuvieron, "
    "tuvieron, anduvieron. -eron est réservé aux radicaux en -j-.",
    "Compare estuve, tuve et anduve.")

# ------------------------------------------------------------- 3. vowel change
for inf, base, alt, pres, change in VOCAL_VERBS:
    forms, rule, cands = vocal_class(inf, base, alt, pres, change)
    cue = "Le changement de voyelle ne touche que les 3<sup>es</sup> personnes."
    for p in range(6):
        form_question(VOCAL_CAT, inf, inf, f"<b>{inf}</b>", forms, rule, cands, p, cue)
        sentence_question(VOCAL_CAT, inf, inf, forms, rule, cands, p)

G = "regles-vocalique"
rule_question(VOCAL_CAT, G,
    "Au pretérito indefinido, à quelles personnes dormir, pedir, sentir, preferir et seguir changent-ils de voyelle ?",
    ["Aux 3<sup>es</sup> personnes du singulier et du pluriel", "À toutes les personnes",
     "À toutes, sauf nosotros et vosotros", "À yo et à tú seulement"],
    "Le changement ne touche que él / ella / usted et ellos / ellas / ustedes : durmió, durmieron ; pidió, "
    "pidieron. Les autres personnes restent régulières : dormí, dormimos. « Toutes sauf nosotros et vosotros » "
    "est la règle du présent (duermo, duermes… dormimos), à ne pas transposer au pretérito.")
rule_question(VOCAL_CAT, G,
    "Quel changement subit le radical de dormir à la 3<sup>e</sup> personne du pretérito indefinido ?",
    ["o → u : durmió, durmieron", "o → ue : duermió, duermieron",
     "o → i : dirmió, dirmieron", "Aucun : dormió, dormieron"],
    "Au pretérito, le o de dormir devient u aux 3<sup>es</sup> personnes : durmió, durmieron. La diphtongue ue "
    "est celle du présent (duermo, duermes) : « duermió » mélange les deux temps.",
    "Pense à la forme du cours : « Él … en un rincón oscuro ».")
rule_question(VOCAL_CAT, G,
    "Quel changement subissent pedir, sentir, preferir et seguir à la 3<sup>e</sup> personne du pretérito indefinido ?",
    ["e → i : pidió, sintió, prefirió, siguió", "e → ie : piedió, sientió, prefierió, sieguió",
     "e → i pour pedir seulement : pidió, sentió", "Aucun : pedió, sentió, preferió, seguió"],
    "Les quatre verbes changent e → i aux 3<sup>es</sup> personnes : pidió, sintió, prefirió, siguió ; pidieron, "
    "sintieron, prefirieron, siguieron. La diphtongue ie est celle du présent (siento, prefiero), pas du pretérito.")
rule_question(VOCAL_CAT, G,
    "Laquelle de ces formes porte à tort un changement de voyelle ?",
    ["durmimos", "durmieron", "pidió", "siguieron"],
    "Nosotros n'est pas une 3<sup>e</sup> personne : on écrit dormimos, sans changement. Durmieron, pidió et "
    "siguieron sont des 3<sup>es</sup> personnes, où le changement o → u ou e → i est obligatoire.",
    "Le changement ne touche que él / ella / usted et ellos / ellas / ustedes.")
rule_question(VOCAL_CAT, G,
    "Pourquoi écrit-on « siguió » avec un u après le g ?",
    ["Pour garder le son du g dur devant i", "Parce que le e du radical devient u",
     "Parce que -uió est une terminaison du pretérito", "Pour marquer la 3<sup>e</sup> personne"],
    "Devant e ou i, gu note le son du g dur : seguir, siguió. Sans le u, « sigió » se lirait avec le son de la "
    "jota. Le changement de seguir est e → i (segu- → sigu-) ; la terminaison reste -ió, comme pour tout verbe "
    "en -ir.")

# ------------------------------------------------------------- 4. stems in -j-
JOTA_RADICALS = {
    "decir": [("dec-", "radical de l'infinitif"), ("dig-", "radical du présent (digo)"),
              ("dic-", "radical du présent (dices)")],
    "traer": [("tra-", "radical de l'infinitif"), ("traig-", "radical du présent (traigo)"),
              ("tray-", "radical du gérondif (trayendo)")],
    "conducir": [("conduc-", "radical de l'infinitif"), ("conduzc-", "radical du présent (conduzco)"),
                 ("condus-", "le radical du pretérito se termine par un j")],
    "producir": [("produc-", "radical de l'infinitif"), ("produzc-", "radical du présent (produzco)"),
                 ("produs-", "le radical du pretérito se termine par un j")],
}
for inf, stem, pres_nos in JOTA_VERBS:
    forms, rule, cands = jota_class(inf, stem, pres_nos)
    cue = f"{inf} a un radical en -j- : attention à la 3<sup>e</sup> personne du pluriel."
    for p in range(6):
        form_question(JOTA_CAT, inf, inf, f"<b>{inf}</b>", forms, rule, cands, p, cue)
        sentence_question(JOTA_CAT, inf, inf, forms, rule, cands, p)
    radical_question(JOTA_CAT, inf, stem + "-", JOTA_RADICALS[inf], forms)

G = "regles-jota"
rule_question(JOTA_CAT, G,
    "Avec ellos, quelle terminaison prennent decir, traer, conducir et producir au pretérito indefinido ?",
    ["-eron : dijeron, trajeron", "-ieron : dijieron, trajieron", "-aron : dijaron, trajaron",
     "-ían : decían, traían"],
    "Après un radical en -j-, la 3<sup>e</sup> personne du pluriel perd le i : dijeron, trajeron, condujeron, "
    "produjeron. « dijieron » est l'erreur la plus fréquente. -aron est la terminaison des verbes en -ar, et "
    "decían, traían sont des imparfaits.")
rule_question(JOTA_CAT, G,
    "Quelles terminaisons prennent les verbes à radical en -j- (dij-, traj-, conduj-, produj-) ?",
    ["-e, -iste, -o, -imos, -isteis, -eron", "-e, -iste, -o, -imos, -isteis, -ieron",
     "-é, -iste, -ió, -imos, -isteis, -ieron", "-é, -aste, -ó, -amos, -asteis, -aron"],
    "Ce sont les terminaisons sans accent des verbes à radical irrégulier, avec -eron au lieu de -ieron à la "
    "3<sup>e</sup> personne du pluriel : dije, dijiste, dijo, dijimos, dijisteis, dijeron. Les terminaisons "
    "accentuées -é, -ió sont celles des verbes réguliers.")
rule_question(JOTA_CAT, G,
    "Laquelle de ces phrases est correcte ?",
    ["Ayer, mi padre condujo hasta Toledo.", "Ayer, mi padre condució hasta Toledo.",
     "Ayer, mi padre condujó hasta Toledo.", "Ayer, mi padre condujió hasta Toledo."],
    "Conducir prend le radical conduj- et la terminaison -o sans accent : condujo. « condució » garde le radical "
    "de l'infinitif, « condujó » ajoute un accent que ces verbes n'ont jamais, et « condujió » prend la "
    "terminaison -ió des verbes réguliers.")

# ------------------------------------------------------------- 5. fully irregular
forms, rule, cands = ser_ir_class()
for p in range(6):
    form_question(TOTAL_CAT, "ser-ir", "ser", "<b>ser</b> (et de <b>ir</b>)", forms, rule, cands, p,
                  "Ser et ir ont les mêmes formes au pretérito indefinido.")
    sentence_question(TOTAL_CAT, "ser-ir", "ser", forms, rule, cands, p)
    sentence_question(TOTAL_CAT, "ser-ir", "ir", forms, rule, cands, p)
for inf, cls in (("dar", dar_class), ("ver", ver_class)):
    forms, rule, cands = cls()
    for p in range(6):
        form_question(TOTAL_CAT, inf, inf, f"<b>{inf}</b>", forms, rule, cands, p,
                      "Les formes d'une seule syllabe ne prennent pas d'accent.")
        sentence_question(TOTAL_CAT, inf, inf, forms, rule, cands, p)

G = "regles-irreguliers"
rule_question(TOTAL_CAT, G,
    "« fue » peut être la forme de quel(s) verbe(s) ?",
    ["De ser et de ir", "De ser seulement", "De ir seulement", "De ser et de estar"],
    "Ser et ir ont les mêmes formes au pretérito indefinido : fui, fuiste, fue, fuimos, fuisteis, fueron. "
    "« Fue valiente » vient de ser, « fue a Madrid » vient de ir. Estar a son propre radical : estuvo.")
rule_question(TOTAL_CAT, G,
    "Dans « Mis abuelos fueron a Madrid en 1960 », quel verbe est conjugué ?",
    ["ir (aller)", "ser (être)", "estar (être, se trouver)", "ver (voir)"],
    "Fueron suivi de « a » + un lieu indique un déplacement : c'est ir (aller). Avec ser, fueron serait suivi d'un "
    "nom ou d'un adjectif (fueron felices). Estar donnerait estuvieron, ver donnerait vieron.",
    "Regarde ce qui suit le verbe : « a Madrid ».")
rule_question(TOTAL_CAT, G,
    "Pourquoi écrit-on « fue », « dio » et « vio » sans accent ?",
    ["Ce sont des mots d'une seule syllabe", "Ce sont des formes de verbes en -ar",
     "L'accent ne se met qu'avec yo", "Ce sont des formes du présent"],
    "Fui, fue, di, dio, vi et vio n'ont qu'une syllabe : un monosyllabe ne prend pas d'accent écrit. "
    "« fué », « dió », « vió » sont des fautes, même si on les voit encore dans de vieux textes.")
rule_question(TOTAL_CAT, G,
    "Comment dit-on « Nous sommes allés au cinéma » ?",
    ["Fuimos al cine.", "Fuemos al cine.", "Íbamos al cine.", "Fuisteis al cine."],
    "Ir au pretérito indefinido avec nosotros : fuimos. « Íbamos » est l'imparfait (nous allions), « fuisteis » "
    "est la forme de vosotros, et « fuemos » n'existe pas : le radical est fui-.")
rule_question(TOTAL_CAT, G,
    "Avec quelles terminaisons dar se conjugue-t-il au pretérito indefinido ?",
    ["Celles des verbes en -er/-ir, sans accent : di, dio", "Celles des verbes en -ar : dé, dó",
     "Celles des verbes en -er/-ir, avec accent : dí, dió", "Celles des verbes à radical irrégulier : de, do"],
    "Dar est en -ar mais prend les terminaisons des verbes en -er/-ir : di, diste, dio, dimos, disteis, dieron. "
    "Di et dio n'ont qu'une syllabe, donc pas d'accent.")
rule_question(TOTAL_CAT, G,
    "Comment dit-on « il est venu » et « il a vu » ?",
    ["vino et vio", "vio et vino", "vino et vino", "vió et vinó"],
    "Venir : vine, viniste, vino… Ver : vi, viste, vio… Vino (il est venu) et vio (il a vu) se ressemblent : "
    "venir a le radical vin-, ver n'a que v-. Vio n'a qu'une syllabe, donc pas d'accent.",
    "Venir a le radical vin- au pretérito indefinido.")

quiz = {
    "titre": "Le pretérito indefinido",
    "niveau": "Terminale, espagnol (niveau B1)",
    "tirage": TIRAGE,
    "questions": questions,
}
OUT.write_text(json.dumps(quiz, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

counts = {c: sum(q["categorie"] == c for q in questions) for c in TIRAGE}
hints = sum("indice" in q for q in questions)
print(f"{OUT.name}: {len(questions)} questions, {hints} hints ({hints / len(questions):.0%})")
for c, n in counts.items():
    groups = sorted({q["groupe"] for q in questions if q["categorie"] == c})
    print(f"  {c}: {n} questions, {len(groups)} groups, {TIRAGE[c]} drawn per run")
