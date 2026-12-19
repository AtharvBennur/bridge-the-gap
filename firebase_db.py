import os
import re
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore


class FirebaseIntegrityError(Exception):
    pass


class DictRow(dict):
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            return None

    def __getitem__(self, key):
        try:
            return super().__getitem__(key)
        except KeyError:
            return None


def _credential_path():
    return os.environ.get(
        "FIREBASE_CREDENTIALS_PATH",
        str(Path(__file__).resolve().parent / ".firebase" / "bridge-the-gap-service-account.json"),
    )


def get_firestore_client():
    if not firebase_admin._apps:
        cred = credentials.Certificate(_credential_path())
        firebase_admin.initialize_app(cred)
    return firestore.client()


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


class FirebaseCursor:
    def __init__(self, connection):
        self.connection = connection
        self.lastrowid = None
        self._rows = []

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def execute(self, sql, params=None):
        params = tuple(params or ())
        normalized = " ".join(sql.strip().split())
        upper = normalized.upper()
        param_index = 0

        if upper.startswith("SELECT"):
            self._rows = self.connection.select(normalized, params)
            return self

        if upper.startswith("INSERT"):
            match = re.match(
                r"INSERT\s+INTO\s+(\w+)\s*\(([^)]+)\)\s*VALUES\s*\(([^)]*)\)",
                normalized,
                re.IGNORECASE,
            )
            if not match:
                raise ValueError("Unsupported Firestore INSERT statement")
            table, columns_text, values_text = match.groups()
            columns = [item.strip() for item in columns_text.split(",")]

            if table == "users":
                existing = self.connection.collection("users").stream()
                if any(doc.to_dict().get("email") == params[1] for doc in existing):
                    raise FirebaseIntegrityError("Email already exists")

            data = {}
            param_index = 0
            for column in columns:
                if "?" in values_text.split(",")[param_index].strip():
                    data[column] = params[param_index]
                    param_index += 1

            numeric_id = self.connection.next_id(table)
            data["id"] = numeric_id
            self.connection.db.collection(table).document(str(numeric_id)).set(data)
            self.lastrowid = numeric_id
            return self

        if upper.startswith("UPDATE"):
            match = re.match(
                r"UPDATE\s+(\w+)\s+SET\s+(.+?)\s+WHERE\s+(.+)",
                normalized,
                re.IGNORECASE,
            )
            if not match:
                raise ValueError("Unsupported Firestore UPDATE statement")
            table, assignments, where_text = match.groups()
            assignment_names = re.findall(r"(\w+)\s*=", assignments)
            param_count = len(re.findall(r"\?", assignments))
            values = list(params[:param_count])

            data = {}
            for name, value in zip(assignment_names, values):
                data[name] = value

            remaining_params = list(params[param_count:])
            target_rows = self.connection.select_rows(table, where_text, remaining_params)
            for row in target_rows:
                self.connection.db.collection(table).document(str(row["id"])).update(data)
            return self

        raise ValueError("Unsupported Firestore SQL operation")


class FirebaseConnection:
    def __init__(self):
        self.db = get_firestore_client()

    def execute(self, sql, params=None):
        cursor = FirebaseCursor(self)
        return cursor.execute(sql, params)

    def commit(self):
        return None

    def close(self):
        return None

    def collection(self, name):
        return self.db.collection(name)

    def next_id(self, table):
        maximum = 0
        for doc in self.db.collection(table).stream():
            maximum = max(maximum, _to_int(doc.to_dict().get("id", 0)) if isinstance(_to_int(doc.to_dict().get("id", 0)), int) else 0)
        return maximum + 1

    def select(self, sql, params):
        upper = sql.upper()
        if " JOIN " in upper:
            return self.select_joined_sessions(sql, params)

        match = re.search(r"FROM\s+(\w+)", sql, re.IGNORECASE)
        if not match:
            return []
        table = match.group(1)
        where_match = re.search(r"\bWHERE\s+(.+)$", sql, re.IGNORECASE)
        where_text = where_match.group(1) if where_match else ""
        return self.select_rows(table, where_text, params)

    def select_joined_sessions(self, sql, params):
        rows = self.select_rows("sessions", "", params)
        result = []
        for row in rows:
            id_match = re.search(r"\bWHERE\s+.*?\bs?\.?id\s*=\s*\?", sql, re.IGNORECASE)
            if id_match and params:
                if row.get("id") != _to_int(params[0]):
                    continue

            if "s.student_id" in sql or "s.retiree_id" in sql:
                where_match = re.search(r"\bWHERE\s+(.+)$", sql, re.IGNORECASE)
                if where_match:
                    field_matches = re.findall(r"(?:s\.)?(student_id|retiree_id)\s*=\s*\?", where_match.group(1), re.IGNORECASE)
                    if field_matches:
                        target_field = field_matches[0]
                        target_value = params[0]
                        if row.get(target_field) != target_value:
                            continue

            student = self.get_row("users", "id", row.get("student_id"))
            retiree = self.get_row("users", "id", row.get("retiree_id"))
            merged = dict(row)
            if "u1.name" in sql:
                merged["student_name"] = student.get("name") if student else None
                merged["mentor_name"] = retiree.get("name") if retiree else None
            if "u.name as retiree_name" in sql:
                merged["retiree_name"] = retiree.get("name") if retiree else None
                merged["avg_rating"] = retiree.get("avg_rating", 0) if retiree else 0
                merged["review_count"] = retiree.get("review_count", 0) if retiree else 0
            if "u.name as student_name" in sql:
                merged["student_name"] = student.get("name") if student else None
                merged["avg_rating"] = student.get("avg_rating", 0) if student else 0
                merged["review_count"] = student.get("review_count", 0) if student else 0
            result.append(DictRow(merged))

        if "ORDER BY s.date DESC" in sql:
            result.sort(key=lambda item: (item.get("date") or "", item.get("time") or ""), reverse=True)
        if "ORDER BY s.date ASC" in sql:
            result.sort(key=lambda item: (item.get("date") or "", item.get("time") or ""), reverse=False)
        return result

    def select_rows(self, table, where_text, params):
        param_index = 0
        rows = []
        for doc in self.db.collection(table).stream():
            data = doc.to_dict()
            data.setdefault("id", _to_int(doc.id))
            rows.append(DictRow(data))

        if not where_text:
            return rows

        filtered = []
        for row in rows:
            matches = True
            clauses = re.split(r"\s+AND\s+", where_text, flags=re.IGNORECASE)
            local_param_index = param_index

            for clause in clauses:
                clause = clause.strip().rstrip(";")

                equality = re.search(
                    r"(?:[su]\.)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\?|[\"']([^\"']*)[\"']|([^\s]+))",
                    clause,
                    re.IGNORECASE,
                )
                if equality:
                    field = equality.group(1)
                    if equality.group(2) == "?":
                        if local_param_index >= len(params):
                            matches = False
                            break
                        value = params[local_param_index]
                        local_param_index += 1
                    else:
                        value = equality.group(3) if equality.group(3) is not None else equality.group(4)
                        value = _to_int(value)
                    if str(row.get(field)) != str(value):
                        matches = False
                        break
                    continue

                in_match = re.search(
                    r"(?:[su]\.)?([A-Za-z_][A-Za-z0-9_]*)\s+IN\s*\(([^)]+)\)",
                    clause,
                    re.IGNORECASE,
                )
                if in_match:
                    field = in_match.group(1)
                    allowed = [item.strip().strip("'").strip('"') for item in in_match.group(2).split(",")]
                    if row.get(field) not in allowed:
                        matches = False
                        break
                    continue

                conflict_match = re.search(
                    r"\((?:[su]\.)?(retiree_id|student_id)\s*=\s*\?\s+OR\s+(?:[su]\.)?(retiree_id|student_id)\s*=\s*\?",
                    where_text,
                    re.IGNORECASE,
                )
                if conflict_match:
                    return self.select_conflicting_sessions(table, params)

            if matches:
                filtered.append(row)
        return filtered

    def select_conflicting_sessions(self, table, params):
        retiree_id, student_id, date, time = params
        rows = []
        for row in self.db.collection(table).stream():
            data = DictRow(row.to_dict())
            data.setdefault("id", _to_int(row.id))
            if (
                (data.get("retiree_id") == retiree_id or data.get("student_id") == student_id)
                and data.get("date") == date
                and data.get("time") == time
                and data.get("status") in ("pending", "accepted")
            ):
                rows.append(data)
        return rows

    def get_row(self, table, field, value):
        for doc in self.db.collection(table).stream():
            data = doc.to_dict()
            if str(data.get(field)) == str(value):
                data.setdefault("id", _to_int(doc.id))
                return DictRow(data)
        return None


def get_db():
    return FirebaseConnection()
