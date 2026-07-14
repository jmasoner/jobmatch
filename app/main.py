import json
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .ats_assist import detect_ats, launch_greenhouse_fill
from .database import get_analysis, init_db, list_analyses, save_analysis
from .email_monitor import fetch_greenhouse_code, scan_inbox
from .postmortem import build_postmortem
from .thankyou import build_thank_you_letter, research_prompts
from .tracker import (
    create_application,
    get_application,
    list_applications,
    list_email_events,
    pipeline_summary,
    update_application,
    upsert_application,
)
from .draft import format_draft_preview, tailored_corpus
from .matcher import analyze_job_description
from .profile import load_profile
from .export import EXPORTS_DIR, build_application_package
from .import_store import clear_last_import, get_last_import, save_last_import
from .job_scraper import import_job_from_url, import_job_payload
from .tailor import generate_suggestions


BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="JobMatch", description="Personal resume matcher — local only")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8765",
        "http://localhost:8765",
        "http://127.0.0.1:8766",
        "http://127.0.0.1:8767",
        "http://127.0.0.1:8768",
        "http://127.0.0.1:8769",
        "http://127.0.0.1:8770",
        "http://127.0.0.1:8771",
        "http://127.0.0.1:8772",
        "http://127.0.0.1:8773",
        "http://127.0.0.1:8774",
        "http://127.0.0.1:8775",
    ],
    allow_origin_regex=r"chrome-extension://.*",
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    profile = load_profile()
    history = list_analyses(10)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "profile_name": profile["contact"]["name"]["value"],
            "profile_source": profile["meta"]["source_file"],
            "history": history,
        },
    )


@app.get("/tracker", response_class=HTMLResponse)
async def tracker_page(request: Request):
    profile = load_profile()
    return templates.TemplateResponse(
        request,
        "tracker.html",
        {
            "profile_name": profile["contact"]["name"]["value"],
            "summary": pipeline_summary(),
            "applications": list_applications(50),
            "email_events": list_email_events(20),
        },
    )


@app.get("/api/profile")
async def api_profile():
    return load_profile()


@app.post("/api/import/url")
async def api_import_url(url: str = Form(...)):
    try:
        data = import_job_from_url(url)
        save_last_import(data)
        return data
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": f"Import failed: {e}"}, status_code=500)


@app.post("/api/import/payload")
async def api_import_payload(
    job_title: str = Form(...),
    company: str = Form(...),
    jd_text: str = Form(...),
    application_url: str = Form(""),
    source: str = Form("browser"),
    source_url: str = Form(""),
    location: str = Form(""),
    salary_note: str = Form(""),
    apply_note: str = Form(""),
):
    try:
        data = import_job_payload(
            job_title=job_title,
            company=company,
            jd_text=jd_text,
            application_url=application_url,
            source=source,
            source_url=source_url,
            location=location,
            salary_note=salary_note,
            apply_note=apply_note,
        )
        save_last_import(data)
        return data
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    except Exception as e:
        return JSONResponse({"error": f"Import failed: {e}"}, status_code=500)


@app.get("/api/import/latest")
async def api_import_latest():
    data = get_last_import()
    if not data:
        return JSONResponse({"error": "No recent import"}, status_code=404)
    return data


@app.post("/api/import/clear")
async def api_import_clear():
    clear_last_import()
    return {"ok": True}


@app.post("/api/analyze")
async def api_analyze(
    jd_text: str = Form(...),
    job_title: str = Form(""),
    company: str = Form(""),
    use_llm: bool = Form(False),
    save: bool = Form(True),
):
    jd_text = jd_text.strip()
    if len(jd_text) < 50:
        return JSONResponse({"error": "Job description too short (min 50 chars)"}, status_code=400)

    match = analyze_job_description(jd_text)
    match_dict = asdict(match)
    suggestions = generate_suggestions(jd_text, match, use_llm=use_llm)

    analysis_id = None
    if save:
        analysis_id = save_analysis(
            jd_text=jd_text,
            match_data=match_dict,
            suggestions_data=suggestions,
            job_title=job_title or None,
            company=company or None,
        )

    return {
        "analysis_id": analysis_id,
        "match": match_dict,
        "suggestions": suggestions,
    }


@app.get("/api/history")
async def api_history():
    return list_analyses(30)


@app.get("/api/history/{analysis_id}")
async def api_history_item(analysis_id: int):
    item = get_analysis(analysis_id)
    if not item:
        return JSONResponse({"error": "Not found"}, status_code=404)
    return item


@app.post("/api/rescore")
async def api_rescore(
    jd_text: str = Form(...),
    accepted_json: str = Form("[]"),
    baseline_score: int = Form(0),
):
    jd_text = jd_text.strip()
    if len(jd_text) < 50:
        return JSONResponse({"error": "Job description too short"}, status_code=400)

    try:
        accepted = json.loads(accepted_json)
    except json.JSONDecodeError:
        return JSONResponse({"error": "Invalid accepted changes JSON"}, status_code=400)

    if not accepted:
        return JSONResponse({"error": "Accept at least one change before rescoring"}, status_code=400)

    profile = load_profile()
    corpus = tailored_corpus(profile, accepted)
    match = analyze_job_description(jd_text, resume_corpus=corpus)
    match_dict = asdict(match)
    preview, validation = format_draft_preview(profile, accepted)

    target_min, target_max = 85, 90
    score = match_dict["score"]
    if score >= target_min:
        target_status = "on_target"
        target_message = f"Score {score}% is within your {target_min}–{target_max}% target."
    elif score >= target_min - 10:
        target_status = "close"
        target_message = (
            f"Score {score}% is close. Edit accepted bullets to naturally include: "
            + ", ".join(match_dict.get("missing", [])[:5])
            or "more JD keywords"
        )
    else:
        target_status = "below"
        target_message = (
            f"Score {score}% is below target. Accept more sections or edit bullets to include: "
            + ", ".join(match_dict.get("missing", [])[:8])
        )

    return {
        "baseline_score": baseline_score,
        "match": match_dict,
        "validation": validation,
        "draft_preview": preview,
        "target": {"min": target_min, "max": target_max, "status": target_status, "message": target_message},
        "delta": score - baseline_score,
        "ready_to_export": score >= target_min,
    }


@app.post("/api/export/package")
async def api_export_package(
    accepted_json: str = Form(...),
    job_title: str = Form(""),
    company: str = Form(""),
    application_url: str = Form(""),
    tailored_score: int = Form(0),
    baseline_score: int = Form(0),
):
    try:
        accepted = json.loads(accepted_json)
    except json.JSONDecodeError:
        return JSONResponse({"error": "Invalid accepted changes JSON"}, status_code=400)

    if not accepted:
        return JSONResponse({"error": "Accept changes before exporting"}, status_code=400)

    if tailored_score < 85:
        return JSONResponse(
            {
                "error": f"Tailored score is {tailored_score}%. Reach 85%+ before exporting.",
                "requires_rescore": True,
            },
            status_code=400,
        )

    pkg = build_application_package(
        accepted=accepted,
        company=company or None,
        job_title=job_title or None,
        application_url=application_url or None,
        tailored_score=tailored_score or None,
    )

    app_id = None
    if company and job_title:
        app_id = upsert_application(
            company=company,
            job_title=job_title,
            application_url=application_url or None,
            baseline_score=baseline_score or None,
            tailored_score=tailored_score,
            status="draft",
            resume_file=Path(pkg["docx_path"]).name,
            notes="Package built — ready to apply",
        )

    ats = detect_ats(application_url) if application_url else {"ats": "unknown", "supported": False}

    return {
        "basename": pkg["basename"],
        "manifest": pkg["manifest"],
        "application_id": app_id,
        "ats": ats,
        "downloads": {
            "resume_docx": f"/api/download/{Path(pkg['docx_path']).name}",
            "resume_pdf": f"/api/download/{Path(pkg['pdf_path']).name}" if pkg["pdf_path"] else None,
            "cover_letter": f"/api/download/{Path(pkg['cover_letter_path']).name}",
            "zip_package": f"/api/download/{Path(pkg['zip_path']).name}",
        },
        "folder": str(EXPORTS_DIR),
    }


@app.post("/api/ats/detect")
async def api_ats_detect(url: str = Form(...)):
    return detect_ats(url)


@app.post("/api/ats/greenhouse/fill")
async def api_greenhouse_fill(
    url: str = Form(...),
    company: str = Form(""),
    job_title: str = Form(""),
    submit: str = Form("false"),
    verification_code: str = Form(""),
):
    do_submit = submit.lower() in ("true", "1", "on", "yes")
    result = launch_greenhouse_fill(
        url,
        submit=do_submit,
        verification_code=verification_code,
        headless=False,
        company=company or None,
        job_title=job_title or None,
    )
    if not result.get("ok"):
        return JSONResponse(result, status_code=400)
    return result


@app.get("/api/ats/greenhouse/code")
async def api_greenhouse_code(company: str = ""):
    result = fetch_greenhouse_code(company)
    if not result.get("ok"):
        return JSONResponse(result, status_code=404)
    return result


@app.get("/api/download/{filename}")
async def api_download(filename: str):
    if ".." in filename or "/" in filename or "\\" in filename:
        return JSONResponse({"error": "Invalid filename"}, status_code=400)

    path = EXPORTS_DIR / filename
    if not path.exists():
        return JSONResponse({"error": "File not found"}, status_code=404)

    media = "application/octet-stream"
    lower = filename.lower()
    if lower.endswith(".pdf"):
        media = "application/pdf"
    elif lower.endswith(".docx"):
        media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif lower.endswith(".zip"):
        media = "application/zip"
    elif lower.endswith(".json"):
        media = "application/json"

    return FileResponse(path, media_type=media, filename=filename)


@app.get("/api/tracker/summary")
async def api_tracker_summary():
    return pipeline_summary()


@app.get("/api/tracker/applications")
async def api_tracker_applications():
    return list_applications(100)


@app.get("/api/tracker/applications/{app_id}")
async def api_tracker_application(app_id: int):
    app = get_application(app_id)
    if not app:
        return JSONResponse({"error": "Not found"}, status_code=404)
    return app


@app.post("/api/tracker/applications")
async def api_create_application(
    company: str = Form(...),
    job_title: str = Form(...),
    application_url: str = Form(""),
    jd_text: str = Form(""),
    status: str = Form("applied"),
    baseline_score: int = Form(0),
    tailored_score: int = Form(0),
    expected_ote: str = Form(""),
    notes: str = Form(""),
):
    app_id = upsert_application(
        company=company,
        job_title=job_title,
        application_url=application_url or None,
        jd_text=jd_text or None,
        baseline_score=baseline_score or None,
        tailored_score=tailored_score or None,
        status=status,
        expected_ote=expected_ote or None,
        notes=notes or None,
    )
    return {"id": app_id}


@app.patch("/api/tracker/applications/{app_id}")
async def api_patch_application(app_id: int, request: Request):
    body = await request.json()
    if not update_application(app_id, **body):
        return JSONResponse({"error": "No updates"}, status_code=400)
    return get_application(app_id)


@app.post("/api/tracker/applications/{app_id}/status")
async def api_update_status(app_id: int, status: str = Form(...), notes: str = Form("")):
    ok = update_application(app_id, status=status, notes=notes or None)
    if not ok:
        return JSONResponse({"error": "Update failed"}, status_code=400)
    return get_application(app_id)


@app.post("/api/tracker/scan-email")
async def api_scan_email():
    return scan_inbox()


@app.post("/api/email/scan")
async def api_email_scan():
    return scan_inbox(days_back=30)


@app.post("/api/tracker/applications/{app_id}/postmortem")
async def api_postmortem(app_id: int, rejection_email: str = Form("")):
    try:
        return build_postmortem(app_id, rejection_email or None)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=404)


@app.post("/api/tracker/applications/{app_id}/thank-you")
async def api_thank_you(
    app_id: int,
    hiring_manager_name: str = Form(""),
    tone: str = Form("post_application"),
):
    try:
        text, path = build_thank_you_letter(
            app_id,
            hiring_manager_name=hiring_manager_name or None,
            tone=tone,
        )
        app = get_application(app_id)
        return {
            "text": text,
            "download": f"/api/download/{path.name}",
            "research": research_prompts(app.get("company", ""), app.get("job_title", "")),
        }
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=404)


@app.get("/api/tracker/applications/{app_id}/research")
async def api_research(app_id: int):
    app = get_application(app_id)
    if not app:
        return JSONResponse({"error": "Not found"}, status_code=404)
    return research_prompts(app.get("company", ""), app.get("job_title", ""))