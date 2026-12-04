"""
Unit test geometry operations helper
"""

import pandas as pd
import geopandas as gpd
import unittest
from shapely.geometry import Polygon, Point

from helpers.geometry_operations import (
    get_selected_objects,
    get_objects_within,
    get_objects_groups as get_objects_groups,
    get_non_concentric_interior_rings,
    get_non_concentric_depressions,
)


class TestGeometryOperations(unittest.TestCase):
    def test_get_objects_within(self):
        a = Polygon([(3, 1), (4, 1), (4, 2), (3, 2)])
        b = Polygon([(1, 0), (8, 0), (8, 3), (1, 3)])

        gdf = gpd.GeoDataFrame(
            pd.DataFrame([{"id": 0, "geometry": a}, {"id": 1, "geometry": b}])
        )

        objects_within = get_objects_within(gdf.iloc[0], 0, gdf)
        self.assertTrue(objects_within.empty)

        objects_within = get_objects_within(gdf.iloc[1], 1, gdf)
        self.assertFalse(objects_within.empty)
        self.assertEqual(objects_within.at[0, "id"], 0)

    def test_get_selected_objects_case_1(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(2, 2).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 100},
                    {"id": 1, "geometry": b, "elevation": 50},
                    {"id": 2, "geometry": c, "elevation": 0},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [0])
        self.assertEqual(objects_surround_peak, [])

    def test_get_selected_objects_case_2(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(2, 2).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 240},
                    {"id": 1, "geometry": b, "elevation": 220},
                    {"id": 2, "geometry": c, "elevation": 250},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [0])
        self.assertEqual(objects_surround_peak, [1])

    def test_get_selected_objects_case_3(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(2, 2).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 240},
                    {"id": 1, "geometry": b, "elevation": 220},
                    {"id": 2, "geometry": c, "elevation": 230},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [0])
        self.assertEqual(objects_surround_peak, [])

    def test_get_selected_objects_case_4(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(2, 2).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 240},
                    {"id": 1, "geometry": b, "elevation": 250},
                    {"id": 2, "geometry": c, "elevation": 220},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [1])
        self.assertEqual(objects_surround_peak, [])

    def test_get_selected_objects_case_5(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 150},
                    {"id": 1, "geometry": b, "elevation": 100},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [0])
        self.assertEqual(objects_surround_peak, [])

    def test_get_selected_objects_case_6(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 100},
                    {"id": 1, "geometry": b, "elevation": 150},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [])
        self.assertEqual(objects_surround_peak, [])

    def test_get_selected_objects_case_7(self):
        a = Point(2, 2).buffer(4)
        b = Point(2, 2).buffer(3)
        c = Point(2, 2).buffer(2)
        d = Point(2, 2).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 100},
                    {"id": 1, "geometry": b, "elevation": 0},
                    {"id": 2, "geometry": c, "elevation": 200},
                    {"id": 3, "geometry": d, "elevation": 150},
                ]
            )
        )

        objects_surround_depression, objects_surround_peak = get_selected_objects(gdf)
        self.assertEqual(objects_surround_depression, [0, 2])
        self.assertEqual(objects_surround_peak, [1])

    def test_get_objects_groups_case_1(self):
        for i in range(1000):
            a = Point(2, 2).buffer(3)
            b = Point(2, 2).buffer(2)

            gdf = gpd.GeoDataFrame(
                pd.DataFrame([{"id": 0, "geometry": a}, {"id": 1, "geometry": b}])
            )

            self.assertCountEqual(get_objects_groups(gdf)[0], [0, 1])

    def test_get_objects_groups_case_2(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(100, 100).buffer(2)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a},
                    {"id": 1, "geometry": b},
                    {"id": 2, "geometry": c},
                ]
            )
        )

        self.assertCountEqual(get_objects_groups(gdf)[0], [0, 1])

    def test_get_objects_groups_case_3(self):
        a = Point(2, 2).buffer(3)
        b = Point(2, 2).buffer(2)
        c = Point(10, 10).buffer(2)
        d = Point(10, 10).buffer(3)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a},
                    {"id": 1, "geometry": b},
                    {"id": 2, "geometry": c},
                    {"id": 3, "geometry": d},
                ]
            )
        )

        self.assertCountEqual(get_objects_groups(gdf)[0], [0, 1])
        self.assertCountEqual(get_objects_groups(gdf)[1], [2, 3])

    def test_get_objects_groups_case_4(self):
        a = Point(3, 3).buffer(10)
        b = Point(6, 6).buffer(1)
        c = Point(2, 2).buffer(2)
        d = Point(2, 2).buffer(1)
        e = Point(1000, 1000).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a},
                    {"id": 1, "geometry": b},
                    {"id": 2, "geometry": c},
                    {"id": 3, "geometry": d},
                    {"id": 4, "geometry": e},
                ]
            )
        )

        self.assertCountEqual(get_objects_groups(gdf)[0], [0, 1])
        self.assertCountEqual(get_objects_groups(gdf)[1], [0, 2, 3])

    def test_get_non_concentric_interior_rings_case_1(self):
        a = Point(4, 4).buffer(100)
        b = Point(4, 4).buffer(2)
        c = Point(4, 4).buffer(1)
        d = Point(0, 0).buffer(1)
        e = Point(10, 10).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 200},
                    {"id": 1, "geometry": b, "elevation": 150},
                    {"id": 2, "geometry": c, "elevation": 100},
                    {"id": 3, "geometry": d, "elevation": 150},
                    {"id": 4, "geometry": e, "elevation": 250},
                ]
            )
        )

        self.assertCountEqual(get_non_concentric_interior_rings([0], gdf), [2, 3])

    def test_get_non_concentric_interior_rings_case_2(self):
        a = Point(4, 4).buffer(5)
        b = Point(4, 4).buffer(2)
        c = Point(4, 4).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 200},
                    {"id": 1, "geometry": b, "elevation": 150},
                    {"id": 2, "geometry": c, "elevation": 100},
                ]
            )
        )

        self.assertCountEqual(get_non_concentric_interior_rings([0], gdf), [])

    def test_get_non_concentric_depressions_case_1(self):
        a = Point(6, 6).buffer(10)
        b = Point(5, 5).buffer(1)
        c = Point(8, 8).buffer(1)
        d = Point(150, 150).buffer(2)
        e = Point(150, 150).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 200},
                    {"id": 1, "geometry": b, "elevation": 100},
                    {"id": 2, "geometry": c, "elevation": 100},
                    {"id": 3, "geometry": d, "elevation": 100},
                    {"id": 4, "geometry": e, "elevation": 50},
                ]
            )
        )

        self.assertCountEqual(get_non_concentric_depressions([0, 3], gdf), [0])

    def test_get_non_concentric_depressions_case_2(self):
        a = Point(5, 5).buffer(10)
        b = Point(5, 5).buffer(2)
        c = Point(5, 5).buffer(1)

        gdf = gpd.GeoDataFrame(
            pd.DataFrame(
                [
                    {"id": 0, "geometry": a, "elevation": 200},
                    {"id": 1, "geometry": b, "elevation": 100},
                    {"id": 2, "geometry": c, "elevation": 50},
                ]
            )
        )

        self.assertCountEqual(get_non_concentric_depressions([0], gdf), [])
