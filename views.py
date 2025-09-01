from flask import Blueprint, render_template, request, redirect, send_file
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from .subjects import COMPULSORY_SUBJECTS, OPTIONAL_SUBJECTS, JSS_SUBJECTS
import json, os, io

views = Blueprint('views', __name__, template_folder='templates', static_folder='static')
analyzer = SentimentIntensityAnalyzer()
DATA_FILE = os.path.join(os.path.dirname(__file__), 'students.json')

# Load existing data
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, 'r') as f:
        students_data = json.load(f)
else:
    students_data = []

def get_student(adm_no):
    for student in students_data:
        if student['adm_no'].lower() == adm_no.lower():
            return student
    return None

def compute_ranks():
    for student in students_data:
        total_score = 0
        count = 0
        for stype in ['compulsory','optional']:
            if stype in student:
                for sub, info in student[stype].items():
                    total_score += info['score']
                    count += 1
        student['total'] = total_score
        student['average'] = round(total_score / count, 2) if count > 0 else 0
    students_data.sort(key=lambda x: x['total'], reverse=True)
    for idx, student in enumerate(students_data):
        student['rank'] = idx + 1

@views.route('/', methods=['GET'])
def home():
    compute_ranks()

    # Precompute rowspan per student
    students_with_rowspan = []
    for student in students_data:
        count = 0
        for stype in ['compulsory', 'optional']:
            if stype in student:
                count += len(student[stype])
        student_copy = student.copy()
        student_copy['rowspan'] = count
        students_with_rowspan.append(student_copy)

    return render_template(
        'index.html',
        students=students_with_rowspan,
        compulsory=COMPULSORY_SUBJECTS,
        optional=OPTIONAL_SUBJECTS
    )

@views.route('/submit', methods=['POST'])
def submit():
    adm_no = request.form['adm_no']
    name = request.form['name']
    subject_type = request.form['subject_type']  # 'compulsory' or 'optional'
    subject = request.form['subject']
    score = int(request.form['score'])
    comment = request.form['comment']

    # Sentiment analysis
    compound = analyzer.polarity_scores(comment)['compound']
    if compound >= 0.05:
        sentiment = "Positive"
    elif compound <= -0.05:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    # Add or update student
    student = get_student(adm_no)
    if student:
        if subject_type not in student:
            student[subject_type] = {}
        student[subject_type][subject] = {"score": score, "comment": comment, "sentiment": sentiment}
    else:
        student = {
            "adm_no": adm_no,
            "name": name,
            subject_type: {subject: {"score": score, "comment": comment, "sentiment": sentiment}}
        }
        students_data.append(student)

    with open(DATA_FILE, 'w') as f:
        json.dump(students_data, f, indent=4)

    return redirect('/')

@views.route('/report/<adm_no>')
def report(adm_no):
    student = get_student(adm_no)
    if not student:
        return "Student not found", 404
    compute_ranks()
    return render_template('report.html', student=student)
