# WikiNav — Ανακάλυψη Γνώσης σε Βάσεις Δεδομένων (KDD)

Ομαδική εργασία ανάλυσης της δομής και της ανθρώπινης πλοήγησης στη Wikipedia, βασισμένη στο σύνολο δεδομένων **Wikispeedia** (Stanford SNAP).

## 1. Προαπαιτούμενα & Αρχικό Setup (γίνεται μία φορά)

1. **Κλωνοποίηση αποθετηρίου:**
   ```bash
   git clone https://github.com/vmilikos/wikinav-kdd.git
   cd wikinav-kdd
   ```

2. **Δημιουργία & ενεργοποίηση εικονικού περιβάλλοντος Python (3.10–3.12):**
   ```powershell
   python -m venv .venv

   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # Windows (CMD):
   # .venv\Scripts\activate.bat
   # macOS / Linux:
   # source .venv/bin/activate
   ```
   *(Σημείωση PowerShell: αν εμφανιστεί σφάλμα execution policy, τρέξτε μία φορά `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.)*

3. **Εγκατάσταση βιβλιοθηκών:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Τοποθέτηση δεδομένων (τοπικά — δεν ανεβαίνουν στο GitHub):**
   Κατεβάστε το `wikispeedia_paths-and-graph.tar.gz` από το [Stanford SNAP](https://snap.stanford.edu/data/wikispeedia.html) και αποσυμπιέστε τα 6 αρχεία (`articles.tsv`, `categories.tsv`, `links.tsv`, `paths_finished.tsv`, `paths_unfinished.tsv`, `shortest-path-distance-matrix.txt`) απευθείας μέσα στον φάκελο `data/raw/`.

5. **Έλεγχος εγκατάστασης:**
   ```bash
   python -m src.common
   ```

## 2. Δομή Έργου

```text
wikinav-kdd/
├── data/
│   ├── raw/          # Αρχικά αρχεία SNAP (τοπικά, εκτός Git)
│   └── processed/    # Καθαρισμένα datasets & ενδιάμεσα CSV (παράγονται τοπικά)
├── src/
│   ├── config.py     # Κοινά paths (pathlib) και RANDOM_SEED = 42
│   ├── common.py     # Loaders, parser διαδρομών (<), URL decoding, κατηγορίες, degrees
│   └── ...           # Scripts ανά module (a0..a3, b1..b3, c1..c2, module_d, s1..s2)
└── outputs/          # Διαγράμματα PNG & πίνακες CSV ανά module
```

## 3. Εκτέλεση Scripts

Όλα τα scripts εκτελούνται **πάντα από τον κεντρικό φάκελο `wikinav-kdd/`** με `-m` (ώστε να λειτουργούν σωστά τα imports από το `src/`):

```bash
python -m src.common          # Έλεγχος φόρτωσης δεδομένων
# Φάση 1 — Module Α
python -m src.a0_cleaning     # Α.3: Καθαρισμός θορύβου (παράγει data/processed/)
python -m src.a1_stats        # Α.1 & Α.2: Βασικά στατιστικά & κατανομές (RAW)
python -m src.a2_efficiency   # Α.4 & Α.5: Αποδοτικότητα & επισκεψιμότητα
python -m src.a3_sessions     # Α.6: Συνεδρίες 30' & heatmap μεταβάσεων
```
*(Οι εντολές των Φάσεων 2 και 3 προστίθενται εδώ μόλις ολοκληρωθούν τα αντίστοιχα modules.)*

## 4. Κανόνες Συνεργασίας Git & Αναπαραγωγιμότητας

- **Ποτέ απευθείας push στο `main`.**
- Κάθε task γίνεται σε δικό του branch: `git checkout main` → `git pull` → `git checkout -b feat/<task>` → commit & push → **Pull Request** με Reviewer.
- `RANDOM_SEED = 42` και όλες οι διαδρομές αρχείων ορίζονται κεντρικά στο `src/config.py`.
- Οι βασικές υπερπαράμετροι ορίζονται στην κορυφή κάθε script για εύκολη αλλαγή κατά την προφορική εξέταση.

## 5. Πηγή Δεδομένων (Βιβλιογραφία)

1. R. West, J. Leskovec. *Human Wayfinding in Information Networks*. 21st International World Wide Web Conference (WWW), 2012.
2. R. West, J. Pineau, D. Precup. *Wikispeedia: An Online Game for Inferring Semantic Distances between Concepts*. 21st International Joint Conference on Artificial Intelligence (IJCAI), 2009.
