import geopandas as gpd
import pandas as pd
from time import time
from shapely.geometry import Polygon, Point, LineString


# INPUT_PATH = "../data/input/example_1/example_1.shp"
# INPUT_PATH = "../data/input/topo_final/topo_10ft_4326.shp"
INPUT_PATH = "../data/input/geodb/topo_2ft.gdb"
gdf = gpd.read_file(INPUT_PATH)

print(gdf.shape)
print(gdf.head())

# polygon_a = gdf.iloc[0]["geometry"]

aux = time()
for index, row in gdf.iloc[0:10].iterrows():
    result = gdf["geometry"].within(row["geometry"])
    # print(result)
print(time() - aux)


# Create new spatial index
aux = time()
sindex = gdf.sindex
for index, row in gdf.iloc[0:10].iterrows():
    possible_matches_index = list(sindex.intersection(row["geometry"].bounds))
    possible_matches = gdf.iloc[possible_matches_index]
    result = possible_matches.within(row["geometry"])
    # print(result)
print(time() - aux)
