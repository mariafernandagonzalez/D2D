import pandas as pd
import geopandas as gpd #Use to store polygon shapes and for spatial operations. 
from shapely import wkt #Used to convert the wkt column in Rob's reference data.
from timezonefinder import TimezoneFinder 
import pytz

co2_data = pd.read_csv("CO2_olympic.csv")
ref_data = pd.read_csv("locations_reference.csv")

tf = TimezoneFinder() #package that can find timezones based off our lat/lon

#Convert the long/lat data into a Point() object. 
co2_geodata = gpd.GeoDataFrame( 
    co2_data,
    geometry=gpd.points_from_xy(co2_data["longitude"], co2_data["latitude"]),
    crs="EPSG:4326" #default coordinaate system. 
)

#Convert the wkt strings into Polygon() object. 
ref_geodata = gpd.GeoDataFrame(
    ref_data,
    geometry=ref_data["Site Shape WKT"].apply(wkt.loads),
    crs="EPSG:4326"
)

ref_geodata = ref_geodata.to_crs(co2_geodata.crs)

#.sjoin matches a data point's location to its corresponding bounding box.
joined = gpd.sjoin(
    co2_geodata,
    ref_geodata[["Target Name", "geometry"]],
    how="left",
    predicate="within"
)

#Time zones: 
local_times = []
tz_abbrs = [] #UTC, PST, etc. 
for lon, lat, utc_str in zip(joined['longitude'], joined['latitude'], joined['datetime']):
    tz_name = tf.timezone_at(lng=lon, lat=lat) #find corresponding time zone
    utc_dt = pd.to_datetime(utc_str).replace(tzinfo=pytz.utc) #read utc
    #add to local time
    if tz_name: 
        local_dt = utc_dt.astimezone(pytz.timezone(tz_name))
        local_times.append(local_dt.strftime('%m/%d/%y %H:%M'))
        tz_abbrs.append(local_dt.strftime('%Z'))
    else: #if we can't match the time zone, i defaulted to using the og utc datetime
        local_times.append(utc_dt.strftime('%m/%d/%y %H:%M'))
        tz_abbrs.append(local_dt.strftime('UTC'))
joined['local_time'] = local_times
joined['timezone'] = tz_abbrs
#final csv
final_data = joined.drop(columns=["geometry", "index_right"], errors="ignore")
final_data.to_csv("corrected_co2_final1.csv", index=False)
