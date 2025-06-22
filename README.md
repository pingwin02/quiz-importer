# Google Forms Quiz Importer

This script allows you to create, dump, and restore Google Forms quizzes from plain text files or JSON dumps.

## Features

- Parse quiz questions from a simple `.txt` format
- Create a new Google Form quiz with parsed questions
- Dump an existing Google Form quiz to JSON
- Restore a Google Form quiz from a JSON dump (including questions, grading, and images)
- Supports quiz mode and multiple-choice questions with checkboxes
- Avoids adding duplicate questions when updating existing forms

## Requirements

- Python 3.7+
- `google-auth-oauthlib`
- `google-api-python-client`
- Google Cloud project with Forms API enabled
- OAuth 2.0 client secrets JSON file (`client_secrets.json`)

## Setup

1. Enable the Google Forms API in your Google Cloud Console.
2. Download your OAuth 2.0 client secrets file and save it as `client_secrets.json` in the script directory.
3. Install dependencies:
```

pip install google-auth-oauthlib google-api-python-client

````

## Usage

### Create or Update a Form from a `.txt` file

```bash
python txt_to_gform_quiz.py questions.txt
````

* Parses questions from `questions.txt` and creates a new Google Form quiz with the given title.
* If you want to update an existing form, use the `--form` option with the form ID:

```bash
python txt_to_gform_quiz.py questions.txt --form <FORM_ID>
```

### Dump a Form to JSON

```bash
python txt_to_gform_quiz.py --form <FORM_ID> --dump result.json
```

* Dumps the form structure, including questions and images, to `result.json`.

### Restore a Form from JSON

```bash
python txt_to_gform_quiz.py --restore result.json
```

* Creates a new Google Form quiz restoring all questions, grading, and attached images from the JSON dump.

## Text File Format

Questions should be separated by blank lines.

Each question block has this structure:

```
Question text
*Correct answer 1
*Correct answer 2
Incorrect answer 1
Incorrect answer 2
!!!image_filename_or_url (optional, ignored in this script; images are handled on restore)
```

* Lines starting with `*` are correct answers.
* Other lines are incorrect answers.
* The `!!!` line for images is parsed but image attachment works only when restoring from JSON.

## Notes

* The script enables quiz mode on created forms automatically.
* When restoring, it handles grading, multiple-choice options, and attached images.
* Avoids duplicate questions when updating existing forms.
* Image URLs must be valid and accessible for Google Forms to accept them.

---

Created for automating Google Forms quizzes with grading and images.
