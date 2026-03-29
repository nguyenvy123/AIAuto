# backend/api/runner.py
import json, asyncio
from fastapi import APIRouter, HTTPException, Request, WebSocket
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.shared.models import TestCase, TestRun, TestResult, get_db
from backend.shared.utils import new_id, utcnow
from backend.shared.config import settings
from backend.runner.api_runner import run_api_step
from backend.runner.appium_runner import run_ui_steps, check_appium_connection

router = APIRouter()

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}

class RunRequest(BaseModel):
    test_case_ids: Optional[list[str]] = None
    appium_url: str = "http://localhost:4723"
    app_package: Optional[str] = None
    app_activity: Optional[str] = None
    api_base_url: str = "http://localhost:3000"

@router.post("/runs")
async def create_run(body: RunRequest, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    query = db.query(TestCase).filter(TestCase.status == "approved")
    if body.test_case_ids:
        query = query.filter(TestCase.id.in_(body.test_case_ids))
    test_cases = sorted(query.all(), key=lambda tc: (PRIORITY_ORDER.get(tc.priority, 1), tc.id))

    if not test_cases:
        raise HTTPException(400, "No approved test cases to run")

    run = TestRun(
        id=new_id(),
        started_at=utcnow(),
        triggered_by="qa",
        config_json=json.dumps({
            "test_case_ids": [tc.id for tc in test_cases],
            "appium_url": body.appium_url,
            "app_package": body.app_package,
            "app_activity": body.app_activity,
            "api_base_url": body.api_base_url,
        })
    )
    db.add(run)
    db.commit()
    return {"run_id": run.id, "test_case_count": len(test_cases)}

@router.websocket("/ws/run/{run_id}")
async def websocket_run(websocket: WebSocket, run_id: str):
    await websocket.accept()
    app = websocket.app
    db: Session = next(get_db(app.state.engine))

    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        await websocket.send_json({"type": "error", "message": "Run not found"})
        await websocket.close()
        return

    config = json.loads(run.config_json or "{}")
    tc_ids = config.get("test_case_ids", [])
    appium_url = config.get("appium_url", "http://localhost:4723")
    app_package = config.get("app_package")
    app_activity = config.get("app_activity")
    api_base_url = config.get("api_base_url", "http://localhost:3000")

    if not tc_ids:
        await websocket.send_json({"type": "error", "message": "No test cases found in run config"})
        await websocket.close()
        return

    test_cases = sorted(
        db.query(TestCase).filter(TestCase.id.in_(tc_ids)).all(),
        key=lambda tc: (PRIORITY_ORDER.get(tc.priority, 1), tc.id)
    )

    await websocket.send_json({"type": "start", "total": len(test_cases)})

    appium_driver = None
    has_ui = any(tc.type == "ui" for tc in test_cases)
    if has_ui:
        if not check_appium_connection(appium_url):
            await websocket.send_json({"type": "error", "message": f"Cannot connect to Appium at {appium_url}. Start Appium server and emulator first."})
            await websocket.close()
            return
        try:
            from appium import webdriver as appium_webdriver
            capabilities = {
                "platformName": "Android",
                "appium:automationName": "UiAutomator2",
                "appium:app": app_package or "",
                "appium:appPackage": app_package or "",
                "appium:appActivity": app_activity or "",
                "appium:noReset": True,
            }
            appium_driver = appium_webdriver.Remote(f"{appium_url}/wd/hub", capabilities)
        except Exception as e:
            await websocket.send_json({"type": "error", "message": f"Appium driver init failed: {e}"})
            await websocket.close()
            return

    try:
        for i, tc in enumerate(test_cases):
            await websocket.send_json({"type": "progress", "index": i, "tc_id": tc.id, "title": tc.title})
            steps = json.loads(tc.steps_json)

            if tc.type == "api":
                result_status = "pass"
                actual_result = ""
                failed_step_index = None
                for j, step in enumerate(steps):
                    step_result = run_api_step(step, base_url=api_base_url)
                    if step_result["status"] != "pass":
                        result_status = step_result["status"]
                        actual_result = step_result.get("error", "")
                        failed_step_index = j
                        break
            else:  # ui
                ui_result = run_ui_steps(steps, appium_driver)
                result_status = ui_result["status"]
                actual_result = ui_result.get("error") or ""
                failed_step_index = ui_result.get("failed_step_index")

            result = TestResult(
                id=new_id(),
                run_id=run_id,
                test_case_id=tc.id,
                status=result_status,
                actual_result=actual_result,
                failed_step_index=failed_step_index,
                created_at=utcnow(),
            )
            db.add(result)
            db.commit()

            await websocket.send_json({
                "type": "result",
                "tc_id": tc.id,
                "status": result_status,
                "actual_result": actual_result,
            })
            await asyncio.sleep(0.1)
    finally:
        if appium_driver:
            try:
                appium_driver.quit()
            except Exception:
                pass

    run.finished_at = utcnow()
    db.commit()
    await websocket.send_json({"type": "done", "run_id": run_id})

@router.get("/runs/{run_id}/results")
async def get_run_results(run_id: str, request: Request):
    db: Session = next(get_db(request.app.state.engine))
    results = db.query(TestResult).filter(TestResult.run_id == run_id).all()
    return [{"id": r.id, "run_id": r.run_id, "test_case_id": r.test_case_id,
             "status": r.status, "screenshot_path": r.screenshot_path,
             "actual_result": r.actual_result, "failed_step_index": r.failed_step_index,
             "created_at": r.created_at} for r in results]
