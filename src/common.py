"""
Κοινές συναρτήσεις φόρτωσης δεδομένων και προεπεξεργασίας για το project WikiNav.
Χρησιμοποιείται από όλα τα modules (Α, Β, Γ, Δ και Σύνθεση) ώστε να διασφαλίζονται
οι ίδιες συμβάσεις σε όλη την ομάδα.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, List, Set, Tuple
from urllib.parse import unquote

import numpy as np
import pandas as pd

from src.config import DATA_RAW_DIR


# ---------------------------------------------------------------------------
# Εσωτερικός βοηθός ανάγνωσης αρχείων SNAP (παραλείπει γραμμές σχολίων '#')
# ---------------------------------------------------------------------------
def _read_snap_tsv(
    filepath: Path,
    columns: List[str],
    na_values: List[str] | None = None,
) -> pd.DataFrame:
    """Διαβάζει TSV του SNAP παραλείποντας σχόλια (#) και κενές γραμμές."""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line for line in f if line.strip() and not line.startswith("#")]

    return pd.read_csv(
        io.StringIO("".join(lines)),
        sep="\t",
        header=None,
        names=columns,
        keep_default_na=False,
        na_values=na_values if na_values is not None else [],
    )


# ---------------------------------------------------------------------------
# Loaders αρχικών δεδομένων (data/raw/)
# ---------------------------------------------------------------------------
def load_articles(raw_dir: Path = DATA_RAW_DIR) -> pd.DataFrame:
    """Φορτώνει τους 4.604 URL-encoded τίτλους άρθρων."""
    return _read_snap_tsv(raw_dir / "articles.tsv", columns=["article"])


def load_categories(raw_dir: Path = DATA_RAW_DIR) -> pd.DataFrame:
    """
    Φορτώνει τις ιεραρχικές κατηγορίες άρθρων και εξάγει την κατηγορία
    πρώτου επιπέδου (π.χ. 'subject.Science.Physics' -> 'Science').
    """
    df = _read_snap_tsv(raw_dir / "categories.tsv", columns=["article", "category"])
    df["top_category"] = df["category"].str.split(".").str[1]
    return df


def load_links(raw_dir: Path = DATA_RAW_DIR) -> pd.DataFrame:
    """Φορτώνει τους 119.882 κατευθυνόμενους συνδέσμους (source -> target)."""
    return _read_snap_tsv(raw_dir / "links.tsv", columns=["source", "target"])


def load_paths_finished(raw_dir: Path = DATA_RAW_DIR) -> pd.DataFrame:
    """Φορτώνει τις 51.318 ολοκληρωμένες διαδρομές."""
    df = _read_snap_tsv(
        raw_dir / "paths_finished.tsv",
        columns=["hashed_ip", "timestamp", "duration_sec", "path", "rating"],
        na_values=["NULL"],
    )
    df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").astype("Int64")
    df["duration_sec"] = pd.to_numeric(df["duration_sec"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    return df


def load_paths_unfinished(raw_dir: Path = DATA_RAW_DIR) -> pd.DataFrame:
    """Φορτώνει τις 24.875 μη ολοκληρωμένες διαδρομές."""
    df = _read_snap_tsv(
        raw_dir / "paths_unfinished.tsv",
        columns=["hashed_ip", "timestamp", "duration_sec", "path", "target", "type"],
        na_values=["NULL"],
    )
    df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce").astype("Int64")
    df["duration_sec"] = pd.to_numeric(df["duration_sec"], errors="coerce")
    return df


def load_distance_matrix(
    raw_dir: Path = DATA_RAW_DIR,
) -> Tuple[np.ndarray, Dict[str, int]]:
    """
    Φορτώνει τον πίνακα συντομότερων αποστάσεων (4604 x 4604).
    Επιστρέφει:
      - matrix (np.ndarray int8): μήκος σε κλικ/ακμές, ή -1 αν δεν υπάρχει διαδρομή ('_').
      - article_to_idx (dict): αντιστοίχιση URL-encoded άρθρου -> δείκτης γραμμής/στήλης.
    """
    articles = load_articles(raw_dir)["article"].tolist()
    article_to_idx = {art: i for i, art in enumerate(articles)}

    with open(raw_dir / "shortest-path-distance-matrix.txt", "r", encoding="utf-8") as f:
        rows = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    n = len(rows)
    matrix = np.full((n, n), -1, dtype=np.int8)
    for i, row in enumerate(rows):
        for j, ch in enumerate(row):
            if ch != "_":
                matrix[i, j] = int(ch)

    return matrix, article_to_idx


# ---------------------------------------------------------------------------
# Κοινές συναρτήσεις ανάλυσης διαδρομών, ονομάτων, κατηγοριών & degrees
# ---------------------------------------------------------------------------
def parse_path(path_str: str) -> Dict[str, object]:
    """
    Αναλύει μία συμβολοσειρά διαδρομής χωρισμένη με ';'.
    - full_tokens: πλήρης ακολουθία (περιλαμβάνει τα '<').
    - effective_path: αποτελεσματική διαδρομή (αφαιρούνται όσα αναιρέθηκαν με '<').
    - back_clicks: πλήθος κλικ 'πίσω' ('<').
    - full_length: πλήθος στοιχείων της πλήρους διαδρομής (μήκος 1 = 0 κλικ).
    - effective_length: πλήθος άρθρων της αποτελεσματικής διαδρομής.
    """
    tokens = path_str.split(";")
    stack: List[str] = []
    back_clicks = 0

    for token in tokens:
        if token == "<":
            back_clicks += 1
            if stack:
                stack.pop()
        else:
            stack.append(token)

    return {
        "full_tokens": tokens,
        "effective_path": stack,
        "back_clicks": back_clicks,
        "full_length": len(tokens),
        "effective_length": len(stack),
        "start_article": stack[0] if stack else None,
        "end_article": stack[-1] if stack else None,
    }


def decode_article_name(article: str) -> str:
    """
    Αποκωδικοποιεί URL-encoded τίτλο άρθρου ΜΟΝΟ για εμφάνιση σε πίνακες/διαγράμματα.
    Ποτέ μην τη χρησιμοποιείτε για joins ή κλειδιά!
    """
    return unquote(article).replace("_", " ")


def get_primary_category_map(
    articles_df: pd.DataFrame | None = None,
    categories_df: pd.DataFrame | None = None,
    missing_label: str = "Uncategorized",
) -> Dict[str, str]:
    """
    Επιστρέφει λεξικό article -> μία κατηγορία 1ου επιπέδου για όλα τα άρθρα.
    - Άρθρα με πολλαπλές κατηγορίες: επιλέγεται ντετερμινιστικά η πρώτη (αλφαβητικά).
    - Άρθρα χωρίς κατηγορία: παίρνουν την ετικέτα `missing_label`.
    (Ενιαία σύμβαση για Α.5, Α.6, Β.1, Δ.6 — αιτιολογείται στην αναφορά.)
    """
    if articles_df is None:
        articles_df = load_articles()
    if categories_df is None:
        categories_df = load_categories()

    first_cat = (
        categories_df.sort_values(["article", "top_category"])
        .drop_duplicates(subset=["article"], keep="first")
        .set_index("article")["top_category"]
        .to_dict()
    )

    return {
        art: first_cat.get(art, missing_label)
        for art in articles_df["article"]
    }


def get_article_category_sets(
    articles_df: pd.DataFrame | None = None,
    categories_df: pd.DataFrame | None = None,
) -> Dict[str, Set[str]]:
    """
    Επιστρέφει λεξικό article -> σύνολο κατηγοριών σε όλα τα επίπεδα ιεραρχίας
    (χωρίς το πρόθεμα 'subject'), π.χ.:
      'subject.Science.Physics' -> {'Science', 'Science.Physics'}
    Χρησιμοποιείται στο Content-based Recommender (Module Γ — Jaccard).
    """
    if articles_df is None:
        articles_df = load_articles()
    if categories_df is None:
        categories_df = load_categories()

    cat_sets: Dict[str, Set[str]] = {art: set() for art in articles_df["article"]}

    for art, cat in zip(categories_df["article"], categories_df["category"]):
        parts = cat.split(".")
        # Παραλείπουμε το 'subject' (parts[0]) και κρατάμε όλα τα υποεπίπεδα
        for lvl in range(2, len(parts) + 1):
            cat_sets.setdefault(art, set()).add(".".join(parts[1:lvl]))

    return cat_sets


def compute_degrees(
    articles_df: pd.DataFrame | None = None,
    links_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Υπολογίζει in_degree και out_degree για ΟΛΑ τα 4.604 άρθρα (0 για απομονωμένους/dangling κόμβους).
    """
    if articles_df is None:
        articles_df = load_articles()
    if links_df is None:
        links_df = load_links()

    out_deg = links_df["source"].value_counts()
    in_deg = links_df["target"].value_counts()

    deg_df = articles_df[["article"]].copy()
    deg_df["in_degree"] = deg_df["article"].map(in_deg).fillna(0).astype(int)
    deg_df["out_degree"] = deg_df["article"].map(out_deg).fillna(0).astype(int)
    return deg_df


# ---------------------------------------------------------------------------
# Γρήγορο self-test: τρέξε `python -m src.common` από τον κεντρικό φάκελο
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    arts = load_articles()
    cats = load_categories()
    links = load_links()
    fin = load_paths_finished()
    unfin = load_paths_unfinished()
    dist_mat, idx_map = load_distance_matrix()
    degs = compute_degrees(arts, links)
    cat_map = get_primary_category_map(arts, cats)

    print(f"Articles:        {len(arts):,}")
    print(f"Categories rows: {len(cats):,} (Uncategorized articles: {sum(v == 'Uncategorized' for v in cat_map.values())})")
    print(f"Links:           {len(links):,}")
    print(f"Paths finished:  {len(fin):,}")
    print(f"Paths unfinished:{len(unfin):,}")
    print(f"Distance matrix: {dist_mat.shape} (unreachable pairs: {(dist_mat == -1).sum():,})")
    print(f"Degrees table:   {degs.shape} (dangling nodes: {(degs['out_degree'] == 0).sum()})")

    sample = parse_path("Earth;Moon;<;Sun;Mars")
    print("Sample parse_path('Earth;Moon;<;Sun;Mars'):", sample)
    print("Sample decode_article_name('%C3%89tienne_B%C3%A9zout'):", decode_article_name("%C3%89tienne_B%C3%A9zout"))