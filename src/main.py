import requests
from sqlalchemy import func
from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from src.db.database import get_db, engine
from src.db.models import Base, FoodEntry, StepEntry
from src.config import CONFIG
from datetime import datetime, date

# Create the database tables
Base.metadata.create_all(bind=engine)

app = FastAPI()

# Setup templates and static files
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Home route
@app.get("/")
async def home(request: Request, db: Session = Depends(get_db)):
    today = date.today()
    start_of_day = datetime.combine(today, datetime.min.time())
    end_of_day = datetime.combine(today, datetime.max.time())

    # 1. Fetch Today's Food Logs (to show in the list)
    today_food = db.query(FoodEntry).filter(FoodEntry.entry_time >= start_of_day).filter(FoodEntry.entry_time <= end_of_day).all()

    # 2. Fetch Today's Step Totals (for the summary card) — use aggregate SQL and guard None
    step_stats = db.query(
        func.sum(StepEntry.steps).label('total_steps'),
        func.sum(StepEntry.calories_burnt).label('total_burned')
    ).filter(StepEntry.entry_date == today).first()

    if step_stats is None:
        total_steps = 0
        total_burned = 0.0
    else:
        total_steps = int(step_stats.total_steps or 0)
        total_burned = round(float(step_stats.total_burned or 0), 1)
    
    # 3. Render the template with fetched data
    return templates.TemplateResponse("index.html", {
        "request": request, 
        "today_food": today_food,
        "total_steps": total_steps,
        "total_burned": total_burned,
    })

# Add food entry
@app.post("/add-food")
async def add_food(request: Request, food_query: str = Form(...), db: Session = Depends(get_db)):
    # 1. Call Edamam API safely with timeout and guarded parsing
    API_URL = f"https://api.edamam.com/api/food-database/v2/parser?app_id={CONFIG.EDAMAM_APP_ID}&app_key={CONFIG.EDAMAM_APP_KEY}&ingr={food_query}"
    try:
        resp = requests.get(API_URL, timeout=5)
        resp.raise_for_status()
    except requests.RequestException:
        raise HTTPException(status_code=502, detail="Failed to fetch data from food database API")

    # 2. Extract Calories (default to 0 if not found)
    try:
        data = resp.json() if resp.content else {}
        parsed = data.get("parsed") or []
        response = parsed[0] if parsed else {}
        calories_per_100g = response.get('food', {}).get('nutrients', {}).get('ENERC_KCAL', 0) or 0
        food_name = response.get('food', {}).get('label', 'Unknown Food') or "Unknown Food"
        quantity = response.get('quantity', 0) or 0
        measure = response.get('measure') or {}
        weight = (measure.get('weight') or 0) * quantity
        units = measure.get('label') or "undefined"
        calories = (calories_per_100g * weight) / 100 if weight else 0
    except (ValueError, KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="Failed to parse data received from food database API")

    if food_name == "Unknown Food":
        raise HTTPException(status_code=400, detail="Invalid food entry data received")
    elif units == "undefined" or quantity <= 0:
        raise HTTPException(status_code=400, detail="Invalid quantity for the food entry")
    
    # 3. Save to Database
    new_entry = FoodEntry(tag=food_query, food_name=food_name, calories=calories, quantity=quantity, units=units)
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)

    # 4. Return a small snippet of HTML to update the food list using HTMX
    return templates.TemplateResponse("partials/food_item.html", {
        "request": request, 
        "food": new_entry
    })

# Add step entry
@app.post("/add-steps")
async def add_steps(request: Request, steps: int = Form(...), db: Session = Depends(get_db)):
    # Validation: steps must be a positive integer
    if steps is None or steps <= 0:
        raise HTTPException(status_code=400, detail="steps must be a positive integer")

    # 1. Simple Calculation (0.045 cal per step)
    calories_burnt = steps * 0.045
    
    # 2. Save to Database (ensure entry_date is set)
    new_entry = StepEntry(steps=steps, calories_burnt=calories_burnt, entry_date=date.today())
    db.add(new_entry)
    db.commit()

    # 3. Calculate Daily Total using aggregate SQL (avoid pulling all rows)
    agg = db.query(
        func.sum(StepEntry.steps).label('total_steps'),
        func.sum(StepEntry.calories_burnt).label('total_burned')
    ).filter(StepEntry.entry_date == date.today()).first()

    if agg is None:
        sum_steps = 0
        sum_burned = 0.0
    else:
        sum_steps = int(agg.total_steps or 0)
        sum_burned = round(float(agg.total_burned or 0), 2)

    # 4. Return a small snippet of HTML to update the summary card using HTMX
    return templates.TemplateResponse("partials/step_summary.html", {
        "request": request, 
        "total_steps": sum_steps,
        "total_burned": sum_burned
    })