from fastapi import FastAPI, Path, HTTPException, Query    # Importing FastAPI class from fastapi module
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import json

app  = FastAPI()                # Creating an object of FastAPI

class Patient(BaseModel):
    id: Annotated[str, Field(..., description="ID of the patient", examples=["P001"])]
    name: Annotated[str, Field(..., description="Name of the patient")]
    city: Annotated[str, Field(..., description="City where patient lives")]
    age: Annotated[int, Field(..., gt=0, lt=120, description="Age of the patient")]
    gender: Annotated[Literal['male', 'female', 'others'], Field(..., description="Gender of the patient")]
    height: Annotated[float, Field(..., gt=0, description="Height of the patient in mtrs")]
    weight: Annotated[float, Field(..., gt=0, description="Weight of the patient in Kgs")]

    @computed_field
    @property           # Due to @property Python will treat below thing as a field not as a method. And name of the field will be bmi
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height**2), 2)
        return bmi
    
    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'Normal'
        elif self.bmi < 30:
            return 'Overweight'
        else:
            return 'Obese'
        
# Below model will be used for put method
# All fields are optional because there shouldn't be any restriction while updating a patient
class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(gt=0, lt=120, default=None)]
    gender: Annotated[Optional[Literal['male', 'female', 'others']], Field(default=None)]
    height: Annotated[Optional[float], Field(gt=0, default=None)]
    weight: Annotated[Optional[float], Field(gt=0, default=None)]

def get_all_patients():
    with open('patients.json', 'r') as f:
        data = json.load(f) # json.load(f) reads JSON from file and returns as Python Dict
    return data     # Returning JSON data as a dictionary

def save_data(data):
    with open('patients.json', 'w') as f:
        json.dump(data, f)  # Converts a python object/dict to JSON format and writes it to file


@app.get("/")                    # With the help of decorator, Defining a path
def hello():
    return {"message": "Patient Management System API"}

@app.get("/about")
def about():
    return {"message": "A fully functional API to manage your patient records"}

@app.get("/view")
def view():
    data = get_all_patients()
    return data

@app.get("/patient/{patient_id}")
def view_patient(patient_id: str = Path(..., description="ID of the patient in the DB", example="P001")):
    # load all patients
    data = get_all_patients()

    if patient_id in data:          # here 'in' operator will return List/collection of keys of the dict 
        return data[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found")

@app.get('/sort')
def sort_patients(sort_by: str = Query(..., description='Sort on the basis of height, weight or bmi'), order:str = Query('asc', description='sort in asc or desc order')):

    valid_fields = ['height', 'weight', 'bmi']
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f"Invalid field, select from {valid_fields}")
    
    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail="Invalid order, select between asc and desc")
    
    data = get_all_patients()

    sort_order = True if order == 'desc' else False

    # sorted(iterable, key=None, reverse=False) 
    sorted_data = sorted(data.values(), key=lambda x: x.get(sort_by, 0), reverse=sort_order)
    # lambda x - anonymous function that takes each patient dictionary
    # x.get(sort_by, 0) - extracts the value (eg. height, weight, or bmi)
    # If the key doesn't exist, returns 0 as fallback

    return sorted_data

@app.post('/create')
def create_patient(patient: Patient):

    # Load existing data
    data = get_all_patients()

    # Check if the patient already exist
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exists')

    # Add new patient to the database
    # model_dump() is a Pydantic method that converts a pydantic model to Python dict
    data[patient.id] = patient.model_dump(exclude=['id'])

    # save into json file
    save_data(data)

    return JSONResponse(status_code=201, content={'message': 'Patient created successfully'})

@app.put('/edit/{patient_id}')
def update_patient(patient_id: str, patient_update: PatientUpdate):
    data = get_all_patients()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    
    existing_patient_info = data[patient_id]

    toBeUpdated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in toBeUpdated_patient_info.items():
        existing_patient_info[key] = value

    # existing_patient_info -> pydantic object -> updated bmi + verdict 
    existing_patient_info['id'] = patient_id    # patient_id was missing in existing_patient_info, so adding it before converting it
    patient_pydantic_object = Patient(**existing_patient_info)

    # pydantic obj -> dict before saving it
    existing_patient_info = patient_pydantic_object.model_dump(exclude='id')

    # add this dict to data
    data[patient_id] = existing_patient_info

    # save
    save_data(data)

    return JSONResponse(status_code=200, content={"message": "patient updated"})

@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):

    data = get_all_patients()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code=200, content={'message': 'Patient deleted'})