import os

import pandas as pd

RAW_FILE = "data/PLACES_County_2025.csv"
CLEAN_FILE = "data/places_county_clean.csv"
RAW_URL = "https://data.cdc.gov/api/v3/views/swc5-untb/export.csv?accessType=DOWNLOAD"

#Download raw CDC file if missing
if not os.path.exists(RAW_FILE):
    print("Downloading raw data from data.cdc.gov...")
    pd.read_csv(RAW_URL, dtype={"LocationID": str}, thousands=",", low_memory=False).to_csv(RAW_FILE, index=False)

#Read raw data file in, FIPS codes as text
raw = pd.read_csv(RAW_FILE, dtype={"LocationID": str}, low_memory=False)
print("Raw shape:", raw.shape)

#Explore raw file
print("\nMissing values per column:")
print(pd.isnull(raw).sum())
print("\nRows per year:")
print(raw["Year"].value_counts())
print("\nRows per value type:")
print(raw["Data_Value_Type"].value_counts())
print("\nRows per category:")
print(raw["Category"].value_counts())
print("\nFootnotes:")
print(raw["Data_Value_Footnote"].value_counts())

#Drop US summary row, keep county rows
counties = raw[raw["StateAbbr"] != "US"]
states = set(counties["StateAbbr"])

#Find states with no 2023 measures
states_2023 = set(counties[counties["Year"] == 2023]["StateAbbr"])
print("\nStates missing all 2023 measures:", sorted([s for s in states if s not in states_2023]))

#Find states with no social needs measures
social_states = set(counties[counties["Category"] == "Health-Related Social Needs"]["StateAbbr"])
print("States and DC with social needs measures:", len(social_states), "of", len(states))
print("Missing social needs:", sorted([s for s in states if s not in social_states]))

#Keep age-adjusted rows only (counties differ in age)
clean = counties[counties["DataValueTypeID"] == "AgeAdjPrv"]

#Keep columns for app, shorten names
clean = clean[["StateAbbr", "StateDesc", "LocationName", "LocationID", "Category",
               "MeasureId", "Short_Question_Text", "Measure", "Year", "Data_Value",
               "Low_Confidence_Limit", "High_Confidence_Limit", "TotalPop18plus", "Geolocation"]]
clean.columns = ["state", "state_name", "county", "fips", "category", "measure_id", "measure",
                 "description", "year", "value", "low_ci", "high_ci", "adult_pop", "location"]

#Drop suppressed values (Loving County, TX, pop < 50)
clean = clean.dropna()

#Split "POINT (lon lat)" into latitude and longitude
points = [point.strip("POINT ()").split(" ") for point in clean["location"]]
clean["lat"] = [round(float(point[1]), 4) for point in points]
clean["lon"] = [round(float(point[0]), 4) for point in points]
del(clean["location"])

#Rename insurance measure (counts uninsured adults)
clean["measure"] = clean["measure"].replace("Health Insurance", "Lack of Health Insurance")

#Label independent cities sharing a county name
cities = {"24510": "Baltimore city", "29510": "St. Louis city", "51600": "Fairfax city",
          "51620": "Franklin city", "51760": "Richmond city", "51770": "Roanoke city"}
for fips, name in cities.items():
    clean.loc[clean["fips"] == fips, "county"] = name

#Check cleaned data before saving
print("\nClean shape:", clean.shape)
print("Counties:", len(set(clean["fips"])), "States:", len(set(clean["state"])), "Measures:", len(set(clean["measure"])))
print("Duplicate county names left:", len(set(clean["fips"])) - len(set(clean["state"] + clean["county"])))

#Summarize adult obesity across counties
print("\nAdult obesity (age-adjusted %):")
print(clean[clean["measure_id"] == "OBESITY"]["value"].describe())

#Save cleaned file for app
clean.to_csv(CLEAN_FILE, index=False)
print("\nSaved", CLEAN_FILE)
