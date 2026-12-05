import os
import json
import re
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash

app = Flask(__name__)
app.secret_key = "super_secret_key_job_tracker"

UPLOAD_BASE = os.path.join(os.getcwd(), "applications")
RESUME_BASE = os.path.join(os.getcwd(), "resumes")
os.makedirs(UPLOAD_BASE, exist_ok=True)
os.makedirs(RESUME_BASE, exist_ok=True)

def sanitize_name(name):
    """Replace spaces and special characters with underscores."""
    if not name:
        return "Unknown"
    cleaned = re.sub(r'[^\w\-_]', '_', name)
    cleaned = re.sub(r'_+', '_', cleaned)
    return cleaned.strip('_')

@app.route("/", methods=["GET"])
def index():
    jobs = []
    if os.path.exists(UPLOAD_BASE):
        for company_folder in os.listdir(UPLOAD_BASE):
            company_path = os.path.join(UPLOAD_BASE, company_folder)
            if os.path.isdir(company_path):
                for job_folder in os.listdir(company_path):
                    job_path = os.path.join(company_path, job_folder)
                    if os.path.isdir(job_path):
                        meta_file = os.path.join(job_path, "metadata.json")
                        job_data = {
                            "company": company_folder,
                            "job_folder": job_folder,
                            "job_title": job_folder,
                            "link": "#",
                            "platform": "Unknown",
                            "location_name": "N/A",
                            "location_type": "Onsite",
                            "employment_type": "Full-time",
                            "status": "No",
                            "date": "",
                            "resume_filename": None,
                            "screenshot_filename": None
                        }
                        if os.path.exists(meta_file):
                            try:
                                with open(meta_file, "r") as f:
                                    job_data.update(json.load(f))
                            except Exception:
                                pass
                        jobs.append(job_data)
                        
    # Sort jobs by date descending
    jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)

    # Get available master resumes
    master_resumes = []
    if os.path.exists(RESUME_BASE):
        master_resumes = [f for f in os.listdir(RESUME_BASE) if os.path.isfile(os.path.join(RESUME_BASE, f))]

    # Filtering logic
    company_query = request.args.get("company_query", "").strip().lower()
    location_filter = request.args.get("location_type", "")
    employment_filter = request.args.get("employment_type", "")
    status_filter = request.args.get("status", "")

    filtered_jobs = []
    for job in jobs:
        if company_query and company_query not in job.get("company", "").lower():
            continue
        if location_filter and job.get("location_type") != location_filter:
            continue
        if employment_filter and job.get("employment_type") != employment_filter:
            continue
        if status_filter and job.get("status") != status_filter:
            continue
        filtered_jobs.append(job)

    # Pagination parameters
    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        page = 1
        
    per_page = 10
    total_jobs = len(filtered_jobs)
    total_pages = (total_jobs + per_page - 1) // per_page if total_jobs > 0 else 1
    page = max(1, min(page, total_pages))
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_jobs = filtered_jobs[start_idx:end_idx]

    return render_template(
        "index.html", 
        jobs=paginated_jobs, 
        master_resumes=master_resumes,
        page=page, 
        total_pages=total_pages, 
        total_jobs=total_jobs,
        company_query=company_query,
        location_type=location_filter,
        employment_type=employment_filter,
        status=status_filter
    )

@app.route("/add", methods=["POST"])
def add_job():
    company_raw = request.form.get("company")
    job_title_raw = request.form.get("job_title")
    link = request.form.get("link")
    platform = request.form.get("platform")
    location_name = request.form.get("location_name", "N/A")
    location_type = request.form.get("location_type")
    employment_type = request.form.get("employment_type")
    status = request.form.get("status")
    linked_resume = request.form.get("linked_resume")
    screenshot_file = request.files.get("screenshot")

    if not company_raw or not job_title_raw:
        flash("Company and Job Title are required!", "danger")
        return redirect(url_for("index"))

    company_clean = sanitize_name(company_raw)
    date_str = datetime.now().strftime("%Y-%m-%d")
    job_title_clean = sanitize_name(job_title_raw)
    
    job_folder_name = f"{job_title_clean}_{date_str}"
    job_dir = os.path.join(UPLOAD_BASE, company_clean, job_folder_name)
    os.makedirs(job_dir, exist_ok=True)

    screenshot_filename = None
    if screenshot_file and screenshot_file.filename != '':
        screenshot_filename = sanitize_name(screenshot_file.filename)
        screenshot_path = os.path.join(job_dir, screenshot_filename)
        screenshot_file.save(screenshot_path)

    metadata = {
        "company": company_raw,
        "job_title": job_title_raw,
        "link": link,
        "platform": platform,
        "location_name": location_name,
        "location_type": location_type,
        "employment_type": employment_type,
        "status": status,
        "date": date_str,
        "resume_filename": linked_resume,
        "screenshot_filename": screenshot_filename,
        "created_at": datetime.now().isoformat()
    }

    meta_file = os.path.join(job_dir, "metadata.json")
    with open(meta_file, "w") as f:
        json.dump(metadata, f, indent=4)

    flash("Job application saved successfully!", "success")
    return redirect(url_for("index"))

@app.route("/upload_resume", methods=["POST"])
def upload_resume():
    file = request.files.get("master_resume")
    if file and file.filename != '':
        filename = sanitize_name(file.filename)
        file.save(os.path.join(RESUME_BASE, filename))
        flash(f"Master resume '{filename}' uploaded successfully!", "success")
    else:
        flash("No file selected.", "danger")
    return redirect(url_for("index"))

@app.route("/update/<company>/<job_folder>", methods=["POST"])
def update_job(company, job_folder):
    company_clean = sanitize_name(company)
    job_dir = os.path.join(UPLOAD_BASE, company_clean, job_folder)
    meta_file = os.path.join(job_dir, "metadata.json")
    
    if os.path.exists(meta_file):
        try:
            with open(meta_file, "r") as f:
                metadata = json.load(f)
            
            metadata["status"] = request.form.get("status", metadata.get("status"))
            
            with open(meta_file, "w") as f:
                json.dump(metadata, f, indent=4)
                
            flash("Application status updated successfully!", "success")
        except Exception as e:
            flash(f"Error updating status: {str(e)}", "danger")
    else:
        flash("Application folder not found.", "danger")
        
    return redirect(url_for("index"))

@app.route("/download/master/<filename>")
def download_master_resume(filename):
    return send_from_directory(RESUME_BASE, filename, as_attachment=True)

@app.route("/preview/<company>/<job_folder>/<filename>")
def preview_screenshot(company, job_folder, filename):
    company_clean = sanitize_name(company)
    job_dir = os.path.join(UPLOAD_BASE, company_clean, job_folder)
    return send_from_directory(job_dir, filename)

if __name__ == "__main__":
    app.run(debug=True, port=5000)