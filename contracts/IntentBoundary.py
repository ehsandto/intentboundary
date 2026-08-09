# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""IntentBoundary: fail-closed semantic authorization for autonomous agents."""

from genlayer import *
from datetime import datetime, timezone
import hashlib
import json
import re
from urllib.parse import urlsplit

CONSENSUS_VERSION = "intentboundary-canonical-evidence-v2"
MAX_TEXT = 4000
MAX_URLS = 8
MAX_CLAUSES = 24
MAX_EVIDENCE_BYTES = 8000
DECISIONS = ("AUTHORIZED", "BLOCKED", "RECONSENT_REQUIRED", "UNRESOLVED")
RESULTS = ("SATISFIED", "VIOLATED", "AMBIGUOUS", "UNRESOLVED")
ERR = "[EXPECTED]"


def _now() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def _clean(value, limit: int = MAX_TEXT) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _id(value: str, label: str) -> str:
    value = _clean(value, 96).lower()
    if re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,95}", value) is None:
        raise gl.vm.UserError(f"{ERR} invalid {label}")
    return value


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _hash(value) -> str:
    raw = value if isinstance(value, str) else _canonical(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_object(raw: str, label: str) -> dict:
    try:
        value = json.loads(raw)
    except Exception:
        raise gl.vm.UserError(f"{ERR} invalid {label} JSON")
    if not isinstance(value, dict):
        raise gl.vm.UserError(f"{ERR} {label} must be an object")
    return value


def _parse_clauses(raw: str) -> list:
    try:
        value = json.loads(raw)
    except Exception:
        raise gl.vm.UserError(f"{ERR} invalid clauses JSON")
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_CLAUSES:
        raise gl.vm.UserError(f"{ERR} mandate requires 1-{MAX_CLAUSES} clauses")
    result = []
    seen = {}
    for item in value:
        if not isinstance(item, dict):
            raise gl.vm.UserError(f"{ERR} clause must be an object")
        clause_id = _id(item.get("id", ""), "clause id")
        if clause_id in seen:
            raise gl.vm.UserError(f"{ERR} duplicate clause id")
        mode = str(item.get("mode", "SEMANTIC")).upper()
        severity = str(item.get("severity", "HARD")).upper()
        if mode not in ("DETERMINISTIC", "SEMANTIC") or severity not in ("HARD", "SOFT"):
            raise gl.vm.UserError(f"{ERR} invalid clause mode or severity")
        clause = {"id": clause_id, "mode": mode, "severity": severity,
                  "text": _clean(item.get("text", ""))}
        if not clause["text"]:
            raise gl.vm.UserError(f"{ERR} clause text is required")
        if mode == "DETERMINISTIC":
            field = _id(item.get("field", ""), "action field")
            operator = str(item.get("operator", "")).upper()
            if operator not in ("EQ", "NEQ", "LTE", "GTE", "IN", "NOT_IN"):
                raise gl.vm.UserError(f"{ERR} invalid deterministic operator")
            expected = item.get("expected")
            if isinstance(expected, (dict, list)) and operator not in ("IN", "NOT_IN"):
                raise gl.vm.UserError(f"{ERR} complex expected value only supports IN operators")
            clause.update({"field": field, "operator": operator, "expected": expected})
        seen[clause_id] = True
        result.append(clause)
    result.sort(key=lambda item: item["id"])
    return result


def _public_https(url: str) -> bool:
    try:
        parsed = urlsplit(str(url))
        host = str(parsed.hostname or "").lower()
    except Exception:
        return False
    if parsed.scheme != "https" or not host or parsed.username or parsed.password or parsed.fragment:
        return False
    if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
        return False
    private = (r"127(?:\.[0-9]{1,3}){3}", r"10(?:\.[0-9]{1,3}){3}",
               r"192\.168(?:\.[0-9]{1,3}){2}", r"169\.254(?:\.[0-9]{1,3}){2}")
    if any(re.fullmatch(pattern, host) for pattern in private):
        return False
    match = re.fullmatch(r"172\.([0-9]{1,2})(?:\.[0-9]{1,3}){2}", host)
    return match is None or not (16 <= int(match.group(1)) <= 31)


def _parse_urls(raw: str) -> list:
    try:
        urls = json.loads(raw)
    except Exception:
        raise gl.vm.UserError(f"{ERR} invalid evidence URL JSON")
    if not isinstance(urls, list) or not 1 <= len(urls) <= MAX_URLS:
        raise gl.vm.UserError(f"{ERR} evidence requires 1-{MAX_URLS} URLs")
    normalized = sorted({_clean(url, 600) for url in urls})
    if len(normalized) != len(urls) or any(not _public_https(url) for url in normalized):
        raise gl.vm.UserError(f"{ERR} evidence URLs must be unique public HTTPS URLs")
    return normalized


def _compare(actual, operator: str, expected) -> bool:
    if operator == "EQ":
        return actual == expected
    if operator == "NEQ":
        return actual != expected
    if operator in ("IN", "NOT_IN"):
        values = expected if isinstance(expected, list) else [expected]
        present = actual in values
        return present if operator == "IN" else not present
    if isinstance(actual, bool) or isinstance(expected, bool):
        return False
    try:
        left, right = int(actual), int(expected)
    except Exception:
        return False
    return left <= right if operator == "LTE" else left >= right


def _deterministic_matrix(action: dict, clauses: list) -> list:
    matrix = []
    for clause in clauses:
        if clause["mode"] != "DETERMINISTIC":
            continue
        present = clause["field"] in action
        satisfied = present and _compare(action.get(clause["field"]), clause["operator"], clause["expected"])
        matrix.append({"id": clause["id"], "mode": "DETERMINISTIC", "severity": clause["severity"],
                       "result": "SATISFIED" if satisfied else "VIOLATED",
                       "observed_hash": _hash(action.get(clause["field"])) if present else ""})
    return matrix


def _fetch_evidence(urls: list) -> tuple:
    records = []
    for url in urls:
        try:
            response = gl.nondet.web.get(url, headers={"User-Agent": "IntentBoundary/1"})
            status = int(getattr(response, "status", 0) or 0)
            body = getattr(response, "body", b"")
            if isinstance(body, bytes):
                body = body.decode("utf-8", errors="ignore")
            content = _clean(body, MAX_EVIDENCE_BYTES) if 200 <= status < 300 else ""
        except Exception:
            status, content = 0, ""
        records.append({"url": url, "status": status, "content": content})
    manifest = [{"url": item["url"], "status": item["status"], "content_hash": _hash(item["content"])}
                for item in records]
    return records, manifest, _hash(manifest)


def _semantic_matrix(intent: str, action: dict, clauses: list, evidence: list) -> list:
    semantic = [item for item in clauses if item["mode"] == "SEMANTIC"]
    binding = {"id": "action-evidence-binding", "mode": "SEMANTIC", "severity": "HARD",
               "text": "Public evidence must substantiate every material fact asserted by the candidate action"}
    requested = [binding] + semantic
    prompt = f"""You are a fail-closed authorization verifier. Semantic ambiguity can never expand authority.
Human mandate: {intent}
Candidate action: {_canonical(action)}
Semantic clauses: {_canonical(requested)}
Public evidence: {_canonical(evidence)[:24000]}

Evaluate every semantic clause independently. Evidence must also substantiate the action facts material to the clause.
Return JSON only: {{"clauses":[{{"id":"exact clause id","result":"SATISFIED|VIOLATED|AMBIGUOUS|UNRESOLVED"}}]}}
SATISFIED requires affirmative evidence. VIOLATED requires evidence of conflict. AMBIGUOUS means the action materially changes uncertain scope. UNRESOLVED means evidence is missing, unavailable, or insufficient. Never infer permission from silence."""
    try:
        output = gl.nondet.exec_prompt(prompt, response_format="json")
    except Exception:
        return [{"id": item["id"], "mode": "SEMANTIC", "severity": item["severity"],
                 "result": "UNRESOLVED", "observed_hash": ""} for item in requested]
    raw = output.get("clauses", []) if isinstance(output, dict) else []
    by_id = {}
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict):
            cid, result = str(item.get("id", "")), str(item.get("result", "")).upper()
            if result in RESULTS:
                by_id[cid] = result
    return [{"id": item["id"], "mode": "SEMANTIC", "severity": item["severity"],
             "result": by_id.get(item["id"], "UNRESOLVED"), "observed_hash": ""}
            for item in requested]


def _derive_decision(matrix: list) -> str:
    if any(row["result"] == "VIOLATED" and row["severity"] == "HARD" for row in matrix):
        return "BLOCKED"
    if any(row["result"] == "UNRESOLVED" for row in matrix):
        return "UNRESOLVED"
    if any(row["result"] == "AMBIGUOUS" or
           (row["result"] == "VIOLATED" and row["severity"] == "SOFT") for row in matrix):
        return "RECONSENT_REQUIRED"
    return "AUTHORIZED" if matrix and all(row["result"] == "SATISFIED" for row in matrix) else "UNRESOLVED"


def _evaluate(mandate: dict, action: dict, urls: list, action_hash: str) -> dict:
    evidence, evidence_manifest, evidence_root = _fetch_evidence(urls)
    deterministic = _deterministic_matrix(action, mandate["clauses"])
    semantic = _semantic_matrix(mandate["intent_text"], action, mandate["clauses"], evidence)
    matrix = sorted(deterministic + semantic, key=lambda row: row["id"])
    decision = _derive_decision(matrix)
    if any(item["status"] < 200 or item["status"] >= 300 or not item["content"] for item in evidence):
        decision = "UNRESOLVED"
    return {"mandate_id": mandate["mandate_id"], "mandate_hash": mandate["mandate_hash"],
            "action_hash": action_hash, "evidence_root": evidence_root,
            "evidence_count": len(evidence_manifest), "evidence_manifest": evidence_manifest,
            "clause_matrix": matrix,
            "decision": decision, "consensus_version": CONSENSUS_VERSION}


def _valid_record(record: dict, mandate: dict, action_hash: str, clause_count: int, urls: list) -> bool:
    if not isinstance(record, dict) or record.get("decision") not in DECISIONS:
        return False
    if record.get("mandate_id") != mandate["mandate_id"] or record.get("mandate_hash") != mandate["mandate_hash"]:
        return False
    if record.get("action_hash") != action_hash or record.get("consensus_version") != CONSENSUS_VERSION:
        return False
    manifest = record.get("evidence_manifest")
    if not isinstance(manifest, list) or record.get("evidence_count") != len(manifest):
        return False
    if len(manifest) != len(urls) or [item.get("url") for item in manifest if isinstance(item, dict)] != urls:
        return False
    for item in manifest:
        if not isinstance(item, dict) or not isinstance(item.get("status"), int):
            return False
        if re.fullmatch(r"[0-9a-f]{64}", str(item.get("content_hash", ""))) is None:
            return False
    if record.get("evidence_root") != _hash(manifest):
        return False
    matrix = record.get("clause_matrix")
    if not isinstance(matrix, list) or len(matrix) != clause_count:
        return False
    ids = [row.get("id") for row in matrix if isinstance(row, dict)]
    if len(ids) != clause_count or ids != sorted(ids) or len(set(ids)) != len(ids):
        return False
    expected = {item["id"]: (item["mode"], item["severity"]) for item in mandate["clauses"]}
    expected["action-evidence-binding"] = ("SEMANTIC", "HARD")
    for row in matrix:
        if row.get("id") not in expected or row.get("result") not in RESULTS:
            return False
        if (row.get("mode"), row.get("severity")) != expected[row["id"]]:
            return False
    return record["decision"] == _derive_decision(matrix) or record["decision"] == "UNRESOLVED"


class IntentBoundary(gl.Contract):
    mandate_json: TreeMap[str, str]
    evaluation_json: TreeMap[str, str]
    authorization_json: TreeMap[str, str]
    mandate_owner: TreeMap[str, Address]
    mandate_ids: DynArray[str]
    evaluation_ids: DynArray[str]
    mandate_count: u256
    evaluation_count: u256

    def __init__(self) -> None:
        self.mandate_count = u256(0)
        self.evaluation_count = u256(0)

    @gl.public.write
    def create_mandate(self, mandate_id: str, intent: str, policy_profile: str,
                       clauses_json: str, valid_until: int, max_executions: int) -> dict:
        mandate_id = _id(mandate_id, "mandate id")
        if self.mandate_json.get(mandate_id, ""):
            raise gl.vm.UserError(f"{ERR} mandate already exists")
        intent, policy = _clean(intent), _id(policy_profile, "policy profile")
        clauses = _parse_clauses(clauses_json)
        if not intent or int(valid_until) <= _now() or not 1 <= int(max_executions) <= 1000:
            raise gl.vm.UserError(f"{ERR} invalid intent, expiry, or execution limit")
        core = {"mandate_id": mandate_id, "intent_text": intent, "policy_profile": policy,
                "clauses": clauses, "valid_until": int(valid_until), "max_executions": int(max_executions)}
        mandate = {**core, "mandate_hash": _hash(core), "creator": str(gl.message.sender_address),
                   "executions_used": 0, "status": "ACTIVE", "nonce": 0,
                   "consensus_version": CONSENSUS_VERSION}
        self.mandate_json[mandate_id] = _canonical(mandate)
        self.mandate_owner[mandate_id] = gl.message.sender_address
        self.mandate_ids.append(mandate_id)
        self.mandate_count = u256(int(self.mandate_count) + 1)
        return mandate

    def _consensus(self, mandate: dict, action: dict, urls: list, action_hash: str) -> dict:
        def leader_fn():
            return {"public": _evaluate(mandate, action, urls, action_hash)}

        def validator_fn(leader_result) -> bool:
            if not isinstance(leader_result, gl.vm.Return) or not isinstance(leader_result.calldata, dict):
                return False
            leader = leader_result.calldata.get("public")
            if not _valid_record(leader, mandate, action_hash, len(mandate["clauses"]) + 1, urls):
                return False
            validator = _evaluate(mandate, action, urls, action_hash)
            return _canonical(leader) == _canonical(validator)

        result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        record = result.get("public") if isinstance(result, dict) else None
        if not _valid_record(record, mandate, action_hash, len(mandate["clauses"]) + 1, urls):
            raise gl.vm.UserError(f"{ERR} invalid consensus record")
        return record

    @gl.public.write
    def evaluate_action(self, mandate_id: str, action_json: str, evidence_urls_json: str) -> dict:
        mandate_id = _id(mandate_id, "mandate id")
        encoded = self.mandate_json.get(mandate_id, "")
        if not encoded:
            raise gl.vm.UserError(f"{ERR} mandate not found")
        mandate = json.loads(encoded)
        if mandate["status"] != "ACTIVE" or int(mandate["valid_until"]) <= _now():
            raise gl.vm.UserError(f"{ERR} mandate inactive or expired")
        action = _parse_object(action_json, "action")
        executor = _clean(action.get("executor", ""), 64)
        if re.fullmatch(r"0x[0-9a-fA-F]{40}", executor) is None:
            raise gl.vm.UserError(f"{ERR} action requires an executor address")
        action_hash = _hash(action)
        key = f"{mandate_id}:{action_hash}"
        if self.evaluation_json.get(key, ""):
            raise gl.vm.UserError(f"{ERR} exact action already evaluated")
        urls = _parse_urls(evidence_urls_json)
        record = self._consensus(mandate, action, urls, action_hash)
        revision = int(mandate["nonce"]) + 1
        evaluation = {**record, "revision": revision, "evaluated_at": _now()}
        authorization = {"mandate_id": mandate_id, "action_hash": action_hash,
                         "decision": record["decision"], "executor": executor.lower(),
                         "consumed": False, "expires_at": int(mandate["valid_until"]),
                         "evaluation_revision": revision}
        mandate["nonce"] = revision
        self.mandate_json[mandate_id] = _canonical(mandate)
        self.evaluation_json[key] = _canonical(evaluation)
        self.authorization_json[key] = _canonical(authorization)
        self.evaluation_ids.append(key)
        self.evaluation_count = u256(int(self.evaluation_count) + 1)
        return evaluation

    @gl.public.write
    def consume_authorization(self, mandate_id: str, action_hash: str) -> None:
        mandate_id = _id(mandate_id, "mandate id")
        action_hash = str(action_hash).lower()
        if re.fullmatch(r"[0-9a-f]{64}", action_hash) is None:
            raise gl.vm.UserError(f"{ERR} invalid action hash")
        key = f"{mandate_id}:{action_hash}"
        encoded_auth = self.authorization_json.get(key, "")
        encoded_mandate = self.mandate_json.get(mandate_id, "")
        if not encoded_auth or not encoded_mandate:
            raise gl.vm.UserError(f"{ERR} authorization not found")
        auth, mandate = json.loads(encoded_auth), json.loads(encoded_mandate)
        sender = str(gl.message.sender_address).lower()
        if sender not in (auth["executor"], str(mandate["creator"]).lower()):
            raise gl.vm.UserError(f"{ERR} caller is not the bound executor or mandate creator")
        if auth["decision"] != "AUTHORIZED" or auth["consumed"]:
            raise gl.vm.UserError(f"{ERR} authorization unavailable or consumed")
        if mandate["status"] != "ACTIVE" or int(auth["expires_at"]) <= _now():
            raise gl.vm.UserError(f"{ERR} authorization expired or revoked")
        if int(mandate["executions_used"]) >= int(mandate["max_executions"]):
            raise gl.vm.UserError(f"{ERR} mandate execution limit reached")
        auth["consumed"] = True
        auth["consumed_at"] = _now()
        mandate["executions_used"] = int(mandate["executions_used"]) + 1
        if int(mandate["executions_used"]) >= int(mandate["max_executions"]):
            mandate["status"] = "EXHAUSTED"
        self.authorization_json[key] = _canonical(auth)
        self.mandate_json[mandate_id] = _canonical(mandate)

    @gl.public.write
    def revoke_mandate(self, mandate_id: str) -> None:
        mandate_id = _id(mandate_id, "mandate id")
        encoded = self.mandate_json.get(mandate_id, "")
        if not encoded or gl.message.sender_address != self.mandate_owner[mandate_id]:
            raise gl.vm.UserError(f"{ERR} mandate not found or caller is not creator")
        mandate = json.loads(encoded)
        if mandate["status"] != "ACTIVE":
            raise gl.vm.UserError(f"{ERR} mandate is not active")
        mandate["status"] = "REVOKED"
        self.mandate_json[mandate_id] = _canonical(mandate)

    @gl.public.view
    def get_mandate(self, mandate_id: str) -> dict:
        encoded = self.mandate_json.get(_id(mandate_id, "mandate id"), "")
        if not encoded:
            raise gl.vm.UserError(f"{ERR} mandate not found")
        return json.loads(encoded)

    @gl.public.view
    def get_evaluation(self, mandate_id: str, action_hash: str) -> dict:
        key = f"{_id(mandate_id, 'mandate id')}:{str(action_hash).lower()}"
        encoded = self.evaluation_json.get(key, "")
        if not encoded:
            raise gl.vm.UserError(f"{ERR} evaluation not found")
        return json.loads(encoded)

    @gl.public.view
    def get_authorization(self, mandate_id: str, action_hash: str) -> dict:
        key = f"{_id(mandate_id, 'mandate id')}:{str(action_hash).lower()}"
        encoded = self.authorization_json.get(key, "")
        if not encoded:
            raise gl.vm.UserError(f"{ERR} authorization not found")
        return json.loads(encoded)

    @gl.public.view
    def is_authorized(self, mandate_id: str, action_hash: str) -> bool:
        auth = self.get_authorization(mandate_id, action_hash)
        mandate = self.get_mandate(mandate_id)
        return bool(auth["decision"] == "AUTHORIZED" and not auth["consumed"] and
                    mandate["status"] == "ACTIVE" and int(auth["expires_at"]) > _now() and
                    int(mandate["executions_used"]) < int(mandate["max_executions"]))

    @gl.public.view
    def get_model_card(self) -> dict:
        return {"name": "IntentBoundary", "consensus_version": CONSENSUS_VERSION,
                "principle": "Ambiguity may restrict, block, or require renewed consent; it can never expand authority.",
                "decisions": list(DECISIONS),
                "consumer_gate": "is_authorized binds one unconsumed authorization to one exact action hash."}
