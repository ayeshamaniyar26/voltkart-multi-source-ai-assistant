from collections import Counter
from math import log, sqrt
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
            passage = body[max(0, start-200):start+2200]
            chunks.append({"location": location, "text": passage,
                           "vector": text_vector(filename + " " + location + " " + passage)})
    return {"filename": filename, "date": date_value, "family": family, "chunks": chunks}


def text_vector(text):
    """Sparse weighted lexical embedding. Keys are stems; values are term counts."""
    stop = {"the", "and", "with", "what", "does", "how", "from", "for", "that", "this",
            "are", "was", "were", "said", "say", "according", "did", "would", "can"}
    return dict(Counter(re.sub(r"(?<=\w{3})s$", "", word)
                        for word in re.findall(r"[^\W_]{3,}", text.casefold()) if word not in stop))


def historical_scope(question):
    text = question.casefold()
    if not re.search(r"\b(?:policy|policies|terms|version|warranty|guidelines)\b", text):
        return None
    iso = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if iso:
        return iso.group(1)
    month_year = re.search(r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+(20\d{2})\b", text)
    if month_year:
        return datetime.strptime(month_year.group(), "%B %Y").strftime("%Y-%m")
    year_version = re.search(r"\b(20\d{2})\s+(?:policy|version|terms)\b", text)
    return year_version.group(1) if year_version else None


def select_evidence(question, documents):
    scope = historical_scope(question)
    query = text_vector(question)
    options = []
    for document in documents:
        if scope and not (document["date"] or "").startswith(scope):
            continue
        for chunk in document["chunks"]:
            vector = chunk.get("vector") or text_vector(document["filename"] + " " + chunk["location"] + " " + chunk["text"])
            options.append((vector, document, chunk))
    if not options:
        return {}
    frequency = Counter(term for vector, _, _ in options for term in vector)
    weights = {term: 1 + log((1 + len(options)) / (1 + count)) for term, count in frequency.items()}

    def relevance(item):
        vector, document, _ = item
        norm = sqrt(sum((1 + log(count)) ** 2 * weights[term] ** 2 for term, count in vector.items())) or 1
        score = sum(query[term] * (1 + log(vector[term])) * weights[term] ** 2 for term in query.keys() & vector.keys()) / norm
        return (score, document["date"] or "")

    evidence = {}
    size = 0
    for _, document, chunk in sorted(options, key=relevance, reverse=True):
        if size + len(chunk["text"]) > 7200:
            continue
        key = str(len(evidence) + 1)
        evidence[key] = {
            "filename": document["filename"], "family": document["family"],
            "date": document["date"], "location": chunk["location"], "text": chunk["text"],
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


def explicit_exclusion(question, evidence):
    """Recover a cited exclusion when a yes/no question names the item explicitly."""
    match = re.fullmatch(r"(?:are|is) (.+?) (?:returnable|eligible for return)\??", question.strip(), re.I)
    if not match:
        return []
    subject = match[1].casefold()
    matches = []
    for source in evidence.values():
        for sentence in re.split(r"(?<=[.!?])\s+|\n", source["text"]):
            words = sentence.casefold()
            subject_present = subject in words or all(
                re.search(rf"\b{re.escape(term)}\b", words) for term in subject.split()
            )
            if subject_present and "not eligible for return" in words:
                matches.append((source, sentence.strip()))
    if len({source["family"] for source, _ in matches}) != 1:
        return []
    source, quote = max(matches, key=lambda pair: pair[0]["date"] or "")
    item = subject.split()[-1]
    if any(other["family"] == source["family"] and (other["date"] or "") > (source["date"] or "")
           and re.search(rf"\b{re.escape(item)}\b", other["text"], re.I)
           for other in evidence.values()):
        return []
    return [{"text": quote, "quote": quote, "filename": source["filename"],
             "date": source["date"], "location": source["location"]}]


def reporting_excerpt(question, evidence):
    """Match a document's explicit reporting field to the role in the question."""
    query = re.fullmatch(r"who does (.+?) report to\??", question.strip(), re.I)
    if not query:
        return []
    role = _concepts(query[1])
    matches = []
    for source in evidence.values():
        for line in source["text"].splitlines():
            quote = line.strip().lstrip("-*• ")
            if re.fullmatch(r"reports? to\s*:\s*\S.*", quote, re.I):
                score = len(role & _concepts(source["family"] + " " + source["text"]))
                if score:
                    matches.append((score, source, quote))
    if not matches:
        return []
    best = max(score for score, _, _ in matches)
    matches = [(source, quote) for score, source, quote in matches if score == best]
    if len({source["family"] for source, _ in matches}) != 1:
        return []
    latest = max(source["date"] or "" for source, _ in matches)
    versions = [(source, quote) for source, quote in matches if (source["date"] or "") == latest]
    if len({quote.casefold() for _, quote in versions}) != 1:
        return []
    source, quote = versions[0]
    return [{"text": quote, "quote": quote, "filename": source["filename"],
             "date": source["date"], "location": source["location"]}]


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
    if re.search(r"\b(?:cost|price|pricing)\b", question, re.I):
        priced = [source for source in evidence.values() if source["family"] in families
                  and re.fullmatch(r"(?:price|pricing|cost|fees)", source["location"].strip(), re.I)
                  and re.search(r"\d", source["text"])]
        if priced:
            latest_price = max(source["date"] or "" for source in priced)
            current = [source for source in priced if (source["date"] or "") == latest_price]
            if (len(current) == 1 and len(current[0]["text"]) <= 600
                    and not any(claim["filename"] == current[0]["filename"]
                                and " ".join(claim["text"].split()) == " ".join(current[0]["text"].split())
                                for claim in claims)):
                source = current[0]
                quote = source["text"]
                claims = [claim for claim in claims
                          if not re.fullmatch(r"(?:price|pricing|cost|fees)", claim["location"].strip(), re.I)]
                claims.insert(0, {"text": " ".join(quote.split()), "quote": quote,
                                  "filename": source["filename"], "date": source["date"],
                                  "location": source["location"]})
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
