import sys
import re
import json
import argparse
from pathlib import Path
from datetime import datetime
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/forms.body",
    "https://www.googleapis.com/auth/forms.responses.readonly"
]

CLIENT_SECRETS = Path("client_secrets.json")
TOKEN_FILE = Path("token.json")


def authenticate():
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    else:
        flow = InstalledAppFlow.from_client_secrets_file(
            CLIENT_SECRETS, SCOPES)
        creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())
    return creds


def parse_txt_questions(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    blocks = re.split(r'\n\s*\n', text.strip())
    parsed = []

    for block in blocks:
        lines = block.strip().splitlines()
        if not lines:
            continue

        question_lines, correct, incorrect = [], [], []
        image_name = ""

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            if line.startswith('!!!'):
                image_name = line[3:].strip()
                continue
            if i == 0 or (i > 0 and not question_lines):
                question_lines.append(line)
                continue
            if line.startswith('*'):
                correct.append(line[1:].strip())
            else:
                incorrect.append(line.strip())

        full_question = ' '.join(question_lines)
        parsed.append({
            'question': full_question,
            'correct': '|'.join(correct),
            'incorrect': '|'.join(incorrect),
            'image': image_name
        })

    return parsed


def build_item(q_text, correct, incorrect, idx, image_data=None):
    corr = [c.strip() for c in correct.split("|") if c.strip()]
    incorr = [i.strip() for i in incorrect.split("|") if i.strip()]
    options = corr + incorr
    item = {
        "createItem": {
            "item": {
                "title": q_text.strip(),
                "questionItem": {
                    "question": {
                        "required": False,
                        "grading": {
                            "pointValue": 1,
                            "correctAnswers": {"answers": [{"value": v} for v in corr]},
                            "whenWrong": {
                                "text": "Correct answers: " + ", ".join(corr)
                            }
                        },
                        "choiceQuestion": {
                            "type": "CHECKBOX",
                            "options": [{"value": v} for v in options],
                            "shuffle": True
                        }
                    }
                }
            },
            "location": {"index": idx}
        }
    }
    if image_data:
        item["createItem"]["item"]["image"] = image_data
    return item


def dump_form(forms, form_id, path):
    form_data = forms.forms().get(formId=form_id).execute()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(form_data, f, ensure_ascii=False, indent=2)
    print(f"✅ Form saved to file: {path}")


def restore_form(forms, path):
    with open(path, encoding="utf-8") as f:
        form_data = json.load(f)

    title = form_data.get("info", {}).get(
        "title", "Restored Quiz") + " (restored)"
    new_form = forms.forms().create(body={"info": {"title": title}}).execute()
    new_form_id = new_form["formId"]

    forms.forms().batchUpdate(
        formId=new_form_id,
        body={"requests": [
            {
                "updateSettings": {
                    "settings": {
                        "quizSettings": {
                            "isQuiz": True
                        }
                    },
                    "updateMask": "quizSettings.isQuiz"
                }
            }
        ]}
    ).execute()

    requests = []
    for idx, item in enumerate(form_data.get("items", [])):
        new_question_item = None
        if "questionItem" in item:
            question = item["questionItem"].get("question", {})
            image = item["questionItem"].get("image", {})
            if image and "contentUri" in image:
                image["sourceUri"] = image.pop("contentUri")
            new_question_item = {"question": question}
            if image and "sourceUri" in image:
                new_question_item["image"] = image


        new_item = {
            "createItem": {
                "item": {
                    "title": item.get("title", ""),
                    "description": item.get("description", ""),
                },
                "location": {"index": idx}
            }
        }

        if new_question_item:
            new_item["createItem"]["item"]["questionItem"] = new_question_item

        item_obj = new_item["createItem"]["item"]
        keys_to_remove = [k for k, v in item_obj.items() if v is None]
        for k in keys_to_remove:
            del item_obj[k]

        requests.append(new_item)

    forms.forms().batchUpdate(formId=new_form_id,
                              body={"requests": requests}).execute()
    print(
        f"✅ Form restored as new: https://docs.google.com/forms/d/{new_form_id}/edit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "file", nargs="?", help="Path to the .txt file with questions (ignored with --restore)")
    parser.add_argument(
        "--form", help="Form ID to update instead of creating a new one")
    parser.add_argument("--dump", help="Path to dump form JSON")
    parser.add_argument("--restore", help="Path to restore form from JSON")
    args = parser.parse_args()

    creds = authenticate()
    forms = build("forms", "v1", credentials=creds, static_discovery=False)

    if args.restore:
        restore_form(forms, args.restore)
        sys.exit(0)

    if not args.file and not args.dump:
        parser.error(
            "You must provide a .txt file with questions, or use --restore or --dump.")

    if args.form:
        form_id = args.form
        existing_form = forms.forms().get(formId=form_id).execute()
        existing_titles = set(item.get("title", "").strip()
                              for item in existing_form.get("items", []))
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        form_title = f"Quiz from {Path(args.file).stem} - {now}"
        form = forms.forms().create(
            body={"info": {"title": form_title}}).execute()
        form_id = form["formId"]

        forms.forms().batchUpdate(
            formId=form_id,
            body={"requests": [
                {
                    "updateSettings": {
                        "settings": {
                            "quizSettings": {
                                "isQuiz": True
                            }
                        },
                        "updateMask": "quizSettings.isQuiz"
                    }
                }
            ]}
        ).execute()

    if args.dump:
        dump_form(forms, form_id, args.dump)
        sys.exit(0)

    rows = parse_txt_questions(args.file)
    requests = []
    for idx, row in enumerate(rows):
        title = row["question"].strip()
        if args.form and title in existing_titles:
            print(
                f"⚠️  Question already exists in the form: \"{title}\" — skipping.")
            continue
        print(f"➕ Adding question: \"{title}\"")
        requests.append(build_item(
            title, row["correct"], row["incorrect"], idx))

    if requests:
        forms.forms().batchUpdate(formId=form_id, body={
            "requests": requests}).execute()
        print(
            f"✅ Form ready! Edit it here: https://docs.google.com/forms/d/{form_id}/edit")
    else:
        print("ℹ️  No new questions to add.")
