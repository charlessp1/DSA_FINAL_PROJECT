# DSA Final Project

## 1. Objective

Build an interactive **Search Engine with a GUI** that indexes the shared documents in `dataset/docs/`, provides **Autocomplete** and **Autocorrect** for better searching, and ranks relevant results. Each group (5 members per group) will implement their chosen Data Structures and Algorithms and submit a **Documentation Paper** describing how those algorithms work and why they were chosen.

---

## 2. Roles and Responsibilities

| Role                                | Responsibilities                                                                                                |
| :---------------------------------- | :-------------------------------------------------------------------------------------------------------------- |
| **Indexing & Ranking Lead**         | Loads `dataset/docs/`, builds the search index, and ranks matching documents.                                   |
| **Autocomplete & Autocorrect Lead** | Implements word suggestions while typing and typo correction.                                                   |
| **GUI Developer**                   | Builds the graphical interface (search bar, suggestion dropdown, _"Did you mean?"_ prompt, and ranked results). |
| **Documentation & Testing Lead**    | Tests the system using `dataset/STANDARD_TEST_CASES.md` and writes the Documentation Paper.                     |

_(Every group member must still understand how the whole project and its algorithms work.)_

---

## 3. Instructions

1. **Use the Shared Dataset:** Load all 30 `.txt` files from `dataset/docs/` without modifying them so all groups produce consistent test results.
2. **Build the GUI Search Engine:** Your app must include:
   - A search bar with **live autocomplete** suggestions.
   - An **autocorrect** feature (_"Did you mean?"_) for misspelled words.
   - **Ranked search results** for single-word and multi-word queries.
3. **Implement Algorithms Yourself:** Write your data structures and search/autocorrect algorithms from scratch (no external search or spellcheck libraries).
4. **Test Your Program:** Verify your search, autocomplete, and autocorrect results against `dataset/STANDARD_TEST_CASES.md`.
5. **Write the Documentation Paper**;
   - **Describe** each algorithm and data structure you used.
   - **Explain why** your group chose those algorithms.
   - Include your test results and each member's contributions.
6. **Submission:** Create a repository on github (set it as public, with a `README` on how to run it) and iclude the link of your repo in the Documentation Paper.

---

## 4. Grading Rubric (100 Points)

| Criteria                       | Points  | Description                                                                                                                    |
| :----------------------------- | :-----: | :----------------------------------------------------------------------------------------------------------------------------- |
| **Search & Ranking Accuracy**  | **30**  | Properly indexes `dataset/docs/` and returns accurate ranked results for single and multi-word queries.                        |
| **Autocomplete & Autocorrect** | **25**  | Accurately suggests words while typing and corrects misspelled queries.                                                        |
| **Interactive GUI**            | **20**  | Clean, working interface with search bar, suggestions, autocorrect prompt, and results display.                                |
| **Documentation Paper**        | **25**  | Clearly describes how the chosen algorithms work, explains why they were selected, and includes test results and member roles. |
| **Total**                      | **100** |                                                                                                                                |
