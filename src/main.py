import json
import requests
from sqlalchemy import func
from fastapi import FastAPI, Request, Depends, Form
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
    print("Today's Food Entries Query:", today_food)  # Debugging line
    # 2. Fetch Today's Step Totals (for the summary card)
    step_stats = db.query(
        func.sum(StepEntry.steps).label('total_steps'),
        func.sum(StepEntry.calories_burnt).label('total_burned')
    ).filter(StepEntry.entry_date == today).first()
    
    # 3. Render the template with fetched data
    return templates.TemplateResponse("index.html", {
        "request": request, 
        "today_food": today_food,
        "total_steps": step_stats.total_steps or 0,
        "total_burned": round(step_stats.total_burned or 0, 1),
    })

# Add food entry
@app.post("/add-food")
async def add_food(request: Request, food_query: str = Form(...), db: Session = Depends(get_db)):
    # 1. Call Edamam API
    API_URL = f"https://api.edamam.com/api/food-database/v2/parser?app_id={CONFIG.EDAMAM_APP_ID}&app_key={CONFIG.EDAMAM_APP_KEY}&ingr={food_query}"
    response = requests.get(API_URL).json()
    response = response['parsed'][0]

    print("Edamam API Response:", json.dumps(response, indent=4))  # Debugging line

    # 2. Extract Calories (default to 0 if not found)
    try:
        calories_per_100g = response['food']['nutrients']['ENERC_KCAL']
        food_name = response['food']['label']
        quantity = response['quantity']
        weight = response['measure']['weight'] * quantity
        units = response['measure']['label']
        calories = (calories_per_100g * weight) / 100
    except (IndexError, KeyError):
        calories = 0
        food_name = "failed to parse"
        quantity = 0
        units = "undefined"

    print(f"Parsed Food: {food_name}, Calories: {calories}, Quantity: {quantity}, Units: {units}")  # Debugging line

    # 3. Save to Database
    new_entry = FoodEntry(tag=food_query, food_name=food_name, calories=calories, quantity=quantity, units=units)
    db.add(new_entry)
    db.commit()

    print("New food entry added to DB")  # Debugging line

    # 4. Return a small snippet of HTML to update the food list using HTMX
    return templates.TemplateResponse("partials/food_item.html", {
        "request": request, 
        "food": new_entry
    })

# Add step entry
@app.post("/add-steps")
async def add_steps(request: Request, steps: int = Form(...), db: Session = Depends(get_db)):
    # 1. Simple Calculation (0.045 cal per step)
    calories_burnt = steps * 0.045
    
    # 2. Save to Database
    new_entry = StepEntry(steps=steps, calories_burnt=calories_burnt)
    db.add(new_entry)
    db.commit()

    # 3. Calculate Daily Total (for the summary card)
    today = date.today()
    total_steps = db.query(StepEntry).filter(StepEntry.entry_date == today).all()
    sum_steps = sum(item.steps for item in total_steps)
    sum_burned = sum(item.calories_burnt for item in total_steps)

    # 4. Return a small snippet of HTML to update the summary card using HTMX
    return templates.TemplateResponse("partials/step_summary.html", {
        "request": request, 
        "total_steps": sum_steps,
        "total_burned": round(sum_burned, 2)
    })