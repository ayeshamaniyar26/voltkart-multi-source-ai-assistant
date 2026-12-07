import io
import re
import unicodedata
import zipfile
from datetime import date, datetime
from pathlib import Path

from docx import Document
from pypdf import PdfReader

DATE = re.compile(r"(?<!\d)(\d{4})[-_](\d{2})[-_](\d{2})(?!\d)")
DATE_LABEL = re.compile(r"(?:document|effective|revision|version)\s*date\s*:?\s*", re.I)
MAX_TEXT = 160_000


def dated(text):
    match = DATE.search(text)
    if match:
        try:
            return date(*map(int, match.groups())).isoformat()
        except ValueError:
            pass
    words = re.search(r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b", text)
    if words:
        for pattern in ("%d %B %Y", "%d %b %Y"):
            try:
                return datetime.strptime(words.group(), pattern).date().isoformat()
            except ValueError:
                continue
    return None


def text_sections(text):
    lines = text.splitlines()
    sections = [("Preamble", [])]
    for index, line in enumerate(lines):
        if re.fullmatch(r"[-=]{3,}", line.strip()):
            continue
        if (line.strip() and index + 1 < len(lines)
                and re.fullmatch(r"-{3,}", lines[index + 1].strip())):
            sections.append((line.strip(), []))
        else:
            sections[-1][1].append(line)
    return [(label, "\n".join(body)) for label, body in sections]


def extract(filename, content):
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted or len(reader.pages) > 200:
            raise ValueError("Upload an unencrypted PDF with at most 200 pages.")
        sections = [(f"Page {index}", page.extract_text() or "")
                    for index, page in enumerate(reader.pages, 1)]
    elif suffix == ".docx":
        with zipfile.ZipFile(io.BytesIO(content)) as state:
            if sum(entry.file_size for entry in state.infolist()) > 20_000_000:
                raise ValueError("The expanded Word document exceeds 20 MB.")
        document = Document(io.BytesIO(content))
        sections = [("Document", "")]
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if paragraph.style and paragraph.style.name.startswith("Heading"):
                sections.append((text, ""))
            elif text:
                label, previous = sections[-1]
                sections[-1] = label, previous + "\n" + text
        for index, table in enumerate(document.tables, 1):
            sections.append((f"Table {index}", "\n".join(
                " | ".join(cell.text for cell in row.cells) for row in table.rows)))
    else:
        sections = text_sections(content.decode("utf-8-sig"))

    text = "\n".join(body for _, body in sections)
    if not text.strip() or len(text) > MAX_TEXT:
        raise ValueError("The document must have extractable text and at most 160,000 characters.")
    label = DATE_LABEL.search(text[:4000])
    date_value = dated(text[label.end():label.end()+35]) if label else None
    date_value = date_value or dated(filename)
    family = DATE.sub("", Path(filename).stem)
    family = re.sub(r"[^\w]+|_", " ", family).casefold().strip()
    chunks = []
    for location, body in sections:
        body = body.strip()
        for start in range(0, len(body), 2000):
            chunks.append({"location": location, "text": body[max(0, start-200):start+2200]})
    return {"filename": filename, "date": date_value, "family": family, "chunks": chunks}


def select_evidence(question, documents):
    words = set(re.findall(r"\w{3,}", question.casefold()))
    options = []
    for document in documents:
        for chunk in document["chunks"]:
            terms = set(re.findall(r"\w{3,}", (document["filename"] + " " + chunk["text"]).casefold()))
            options.append((len(words & terms), document, chunk))
    options.sort(key=lambda entry: (entry[0], entry[1]["date"] or ""), reverse=True)
    evidence = {}
    size = 0
    for score, document, chunk in options:
        if size + len(chunk["text"]) > 7200:
            continue
        key = str(len(evidence) + 1)
        evidence[key] = {
            "filename": document["filename"], "family": document["family"],
            "date": document["date"], **chunk,
        }
        size += len(chunk["text"])
    return evidence


def validated_claims(payload, evidence):
    output = []
    claims = payload.get("claims")
    if not isinstance(claims, list):
        return output
    def normalize(text):
        punctuation = str.maketrans({"–": "-", "—": "-", "‑": "-", "’": "'", "‘": "'", "“": '"', "”": '"'})
        return " ".join(unicodedata.normalize("NFKC", text).translate(punctuation).split()).casefold()
    for claim in claims[:12]:
        if not isinstance(claim, dict):
            continue
        source = evidence.get(str(claim.get("source")))
        quote, text = claim.get("quote"), claim.get("text")
        if not (isinstance(quote, str) and isinstance(text, str) and text.strip()):
            continue
        excerpt = normalize(quote)
        if len(excerpt) < 12:
            continue
        if source is None:
            continue
        if excerpt not in normalize(source["text"]):
            matches = [other for other in evidence.values() if excerpt in normalize(other["text"])]
            if len(matches) != 1:
                continue
            source = matches[0]
        output.append({"text": text[:1000], "quote": quote[:1000],
                       "filename": source["filename"], "date": source["date"],
                       "location": source["location"]})
    return output

_DURATION = re.compile(r"\b\d+\s+(?:business\s+|calendar\s+)?(?:minutes?|hours?|days?|weeks?|months?)\b", re.I)
_DURATION_QUESTION = re.compile(r"\b(?:how soon|how long|how many (?:business |calendar )?(?:minutes?|hours?|days?|weeks?|months?)|deadline)\b", re.I)
_STOP = set(
    "how soon long many within should must shall could does take has have about from the a an "
    "of on in to at is are and or when what which for this that after before business calendar minutes hours "
    "days weeks months deadline team worker workers customer customers new old".split()
)


def _concepts(text):
    return {re.sub(r"(?:ing|ed|s)$", "", word) for word in re.findall(r"[a-z]{3,}", text.casefold())
            if word not in _STOP}


def labeled_duration(question, evidence):
    """Match a named group to a documented key/value duration in the matching section."""
    if not re.search(r"\b(?:window|deadline|timeframe|time frame)\b", question, re.I):
        return []
    words = _concepts(question)
    matches = []
    for source in evidence.values():
        if len(words & _concepts(source["location"])) < 2:
            continue
        for row in source["text"].splitlines():
            label, separator, value = row.strip().lstrip("-*• ").partition(":")
            if not separator or not _DURATION.fullmatch(value.strip().rstrip(".")):
                continue
            subject = _concepts(label)
            if not subject or not subject <= words:
                continue
            matches.append((len(subject), source["date"] or "", source, row.strip()))
    if not matches:
        return []
    score = max(match[0] for match in matches)
    ranked = [match for match in matches if match[0] == score]
    if len({match[2]["family"] for match in ranked}) != 1:
        return []
    version = max(match[1] for match in ranked)
    latest = [match for match in ranked if match[1] == version]
    if len({_DURATION.search(match[3]).group().casefold() for match in latest}) != 1:
        return []
    _, _, source, quote = latest[0]
    return [{"text": quote.lstrip("-*• "), "quote": quote, "filename": source["filename"],
             "date": source["date"], "location": source["location"]}]


def duration_excerpt(question, evidence):
    """Return a cited passage for a narrowly identified deadline or duration."""
    labeled = labeled_duration(question, evidence)
    if labeled or not _DURATION_QUESTION.search(question):
        return labeled
    keywords = _concepts(question)
    if not keywords:
        return []
    candidates = []
    for source in evidence.values():
        lines = " ".join(source["text"].split())
        for sentence in re.split(r"(?<=[.!?])\s+", lines):
            matches = list(_DURATION.finditer(sentence))
            if len(matches) != 1 or not 14 < len(sentence) < 430:
                continue
            overlap = keywords & _concepts(sentence)
            if not overlap or len(overlap) * 2 < len(keywords):
                continue
            candidates.append((len(overlap), source["date"] or "", source, sentence.strip()))
    if not candidates:
        return []
    candidates.sort(key=lambda candidate: (candidate[0], candidate[1]), reverse=True)
    score, _, best_source, _ = candidates[0]
    rivals = {source["family"] for match_score, _, source, _ in candidates if match_score == score}
    if len(rivals) != 1:
        return []
    matching_family = [candidate for candidate in candidates
                       if candidate[2]["family"] == best_source["family"] and candidate[0] == score]
    _, chosen_date, source, quote = max(matching_family, key=lambda candidate: candidate[1])
    tied_durations = {
        _DURATION.search(sentence).group().casefold()
        for _, date_value, _, sentence in matching_family if date_value == chosen_date
    }
    if len(tied_durations) != 1:
        return []
    return [{"text": quote, "quote": quote, "filename": source["filename"],
             "date": source["date"], "location": source["location"]}]


def documented_limit(question, evidence, claims):
    if not re.search(r"\b(?:limit|maximum|cap)\b", question, re.I):
        return claims
    confirmed = {claim["filename"] for claim in claims}
    families = {source["family"] for source in evidence.values() if source["filename"] in confirmed}
    if len(families) != 1:
        return claims
    terms = _concepts(question) - {"limit", "maximum", "cap", "number"}
    matches = []
    for source in evidence.values():
        if source["family"] not in families or not terms & _concepts(source["location"]):
            continue
        for statement in re.split(r"(?<=[.!?])\s+", " ".join(source["text"].split())):
            if re.search(r"\b(?:maximum of|limit of|up to|at most|cap of)\s+\d+\s+\w+", statement, re.I):
                matches.append((source["date"] or "", statement, source))
    if not matches:
        return claims
    date = max(item[0] for item in matches)
    latest = {(statement, source["filename"]): source for day, statement, source in matches if day == date}
    if len(latest) != 1:
        return claims
    (statement, filename), source = next(iter(latest.items()))
    answer = [claim for claim in claims if claim["location"] != source["location"]]
    answer.append({"text": "The " + (date or "undated") + " version states: " + statement,
                   "quote": statement, "filename": filename, "date": source["date"],
                   "location": source["location"]})
    return answer
