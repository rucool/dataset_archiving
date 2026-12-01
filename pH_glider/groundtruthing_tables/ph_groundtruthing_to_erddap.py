#!/usr/bin/env python

"""
Author: Lori Garzio on 7/14/2025
Last modified: 7/14/2025
Format pH glider groundtruthing tables to netcdf for sharing in ERDDAP.
Raw files are organized by project.
"""

import datetime as dt
import glob
import numpy as np
import pandas as pd
import yaml
import os
pd.set_option('display.width', 320, "display.max_columns", 15)  # for display in pycharm console


def make_encoding(dataset, fillvalue=-9999.0, datatype=np.float32):
    encoding = dict()

    for k in dataset.data_vars:
        encoding[k] = dict(zlib=True, _FillValue=np.float32(fillvalue), dtype=datatype)

    # add the encoding for time so xarray exports the proper time
    encoding["time"] = dict(calendar="gregorian", zlib=False, _FillValue=None, dtype=np.double)

    return encoding


def main(project):
    maindir = os.path.dirname(os.path.abspath(__file__))
    fdir = os.path.join(maindir, project)
    savefile = os.path.join(maindir, 'output', f'{project}_pH_groundtruthing_erddap.nc')

    gattrs = os.path.join(fdir, 'config', 'global_attrs.yml')
    vattrs = os.path.join(fdir, 'config', 'variable_attrs.yml')

    with open(gattrs) as stream:
        ga = yaml.safe_load(stream)
    with open(vattrs) as stream:
        va = yaml.safe_load(stream)

    files = sorted(glob.glob(os.path.join(fdir, '*.csv')))
    df = pd.DataFrame()
    for f in files:
        deploy = f.split('/')[-1].split('_')[0]
        dff = pd.read_csv(f)
        dff.insert(loc=0, column='glider_trajectory', value=deploy)
        df = pd.concat([df, dff], ignore_index=True)

    # drop columns
    drop_cols = [['time_difference_minutes', 'glider_depth_m']]
    dfcols = df.columns.tolist()
    drop_cols.append([x for x in dfcols if x.endswith('_std')])
    drop_cols.append([x for x in dfcols if '_temp' in x])
    drop_cols.append([x for x in dfcols if '_sal' in x])
    drop_cols = [item for sublist in drop_cols for item in sublist]
    df.drop(drop_cols, axis=1, inplace=True)

    # rename some columns
    rename_cols = {'glider_date': 'glider_time', 'discrete_date': 'time', 'distance_m': 'distance',
                   'discrete_depth_m': 'depth', 'glider_lon': 'longitude_glider', 'glider_lat': 'latitude_glider',
                   'discrete_lon': 'longitude', 'discrete_lat': 'latitude', 'glider_ph': 'pH_glider', 'discrete_ph': 'pH_discrete',
                   'diff_ph': 'pH_difference', 'glider_ta': 'TA_glider', 'discrete_ta': 'TA_discrete', 'diff_ta': 'TA_difference'}
    df.rename(columns=rename_cols, inplace=True)

    # round depth up to the nearest whole number
    #df['depth'] = np.ceil(df['depth']).astype(int)

    # format time
    df['time'] = pd.to_datetime(df['time'])
    df['glider_time'] = pd.to_datetime(df['glider_time'])

    df['time'] = df['time'].map(lambda td:td.strftime('%Y-%m-%d %H:%M'))
    df['glider_time'] = df['glider_time'].map(lambda td:td.strftime('%Y-%m-%d %H:%M'))

    df['time'] = pd.to_datetime(df['time'])
    df['glider_time'] = pd.to_datetime(df['glider_time'])

    df.sort_values(by=['time'], inplace=True)

    # reorder columns
    sortcols = ['glider_trajectory', 'latitude', 'longitude', 'glider_time', 'longitude_glider', 'latitude_glider']
    column_order = sortcols + [col for col in df.columns if col not in sortcols]
    df = df[column_order]
    
    # check the merged dataframe
    tnow = dt.datetime.now(dt.UTC).strftime('%Y%m%d')
    df.to_csv(os.path.join(maindir, 'output', f'{tnow}_{project}_merged_dataframe_to_check.csv'), index=False)

    ds = df.to_xarray()

    ds = ds.swap_dims({'index': 'time'})
    ds = ds.drop_vars('index')

    for variable in list(ds.data_vars):
        try:
            ds[variable].attrs = va[variable]['attrs']
        except KeyError:
            print(f'check {variable}')
        try:  # round to specified number of decimal places
            ds[variable].values = np.round(ds[variable].values, va[variable]['decimal'])
            if va[variable]['decimal'] == 0:
                ds[variable].values = ds[variable].values.astype(int)
        except KeyError:
            continue

    encoding = dict()

    for k in ds.data_vars:
        if k in ['glider_trajectory', 'deployment_recovery', 'collection_method']:
            encoding[k] = dict(zlib=False, dtype=object, _FillValue=None)
        elif k in ['glider_n', 'discrete_n', 'depth', 'distance']:
            encoding[k] = dict(zlib=True, dtype=np.int32, _FillValue=np.int32(-9999))
        else:
            encoding[k] = dict(zlib=True, dtype=np.float32, _FillValue=np.float32(-9999.0))

    # add the encoding for time so xarray exports the proper time
    encoding["time"] = dict(calendar="gregorian", zlib=False, _FillValue=None, dtype=np.double)

    ds = ds.assign_attrs(ga)

    ds.to_netcdf(savefile, encoding=encoding, format="netCDF4", engine="netcdf4")


if __name__ == '__main__':
    project = 'RMI'
    main(project)
