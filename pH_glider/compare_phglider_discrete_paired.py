#!/usr/bin/env python

"""
Author: Lori Garzio on 5/9/2025
Last modified: 6/25/2025
Plot data when two gliders were deployed with pH sensors
"""

import numpy as np
import pandas as pd
import xarray as xr
import os
import math
import pytz
from erddapy import ERDDAP
import cool_maps.plot as cplt
import cartopy.crs as ccrs
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 12})
pd.set_option('display.width', 320, "display.max_columns", 15)  # for display in pycharm console


def haversine(lat1, lon1, lat2, lon2):
    # Convert latitude and longitude from degrees to radians
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    c = 2 * math.asin(math.sqrt(a))
    r = 6371000  # Radius of Earth in meters
    return c * r


def main(fname1, fname2, save_dir):
    # grab water sampling dataset from ERDDAP
    server = 'https://rucool-sampling.marine.rutgers.edu/erddap'
    e = ERDDAP(server=server,
               protocol='tabledap',
               response='csv')
    e.dataset_id = 'pH_glider_carb_chem_water_sampling'
    df = e.to_pandas()
    
    # Remove units from column names
    df.columns = [col.split(' (')[0] for col in df.columns]

    # drop rows without pH
    df = df.dropna(axis=0, how='all', subset=['pH'])

    ds1 = xr.open_dataset(fname1)
    ds1 = ds1.swap_dims({'time': 'profile_time'})
    ds1 = ds1.sortby(ds1.profile_time)
    filename1 = fname1.split('/')[-1]
    deploy1 = f'{filename1.split("-")[0]}-{filename1.split("-")[1]}'

    ds2 = xr.open_dataset(fname2)
    ds2 = ds2.swap_dims({'time': 'profile_time'})
    ds2 = ds2.sortby(ds2.profile_time)
    filename2 = fname2.split('/')[-1]
    deploy2 = f'{filename2.split("-")[0]}-{filename2.split("-")[1]}'

    # subset the dataframe for the glider deployment (some rows are associated with multiple glider deployments)
    df2 = df.loc[df['glider_trajectory'].str.contains(deploy1, na=False)]

    plt_vars = ['chlorophyll_a', 'salinity', 'temperature', 'total_alkalinity', 'pH']
    df_dr = df2.loc[df2['deployment_recovery'] == 'deployment']
    sample_time = np.nanmin(df_dr['time'])
    sample_lat = np.unique(df_dr['latitude'])
    sample_lon = np.unique(df_dr['longitude'])
    collection_method = np.unique(df_dr.collection_method).tolist()

    # discrete water sample metadata
    slat = np.round(sample_lat[0], 4)
    slon = np.round(sample_lon[0], 4)
    sample_meta = f'Sample: {sample_time}'

    # FIRST GLIDER: subset glider data (10 profiles) at the beginning of the deployment
    n = 10
    profiletimes = np.unique(ds1.profile_time.values)
    ptimes = profiletimes[0:n]
    
    dss1 = ds1.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
    
    # if there's barely any pH data, grab the next(previous) 10 profiles
    if np.sum(~np.isnan(dss1.pH)) < 50:
        ptimes = profiletimes[n:n + 10]
        dss1 = ds1.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
        if np.sum(~np.isnan(dss1.pH)) < 50:
            ptimes = profiletimes[n + 10:n + 20]
            dss1 = ds1.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
           
    dss1_t0 = pd.to_datetime(np.nanmin(dss1.time.values))
    dss1_t1 = pd.to_datetime(np.nanmax(dss1.time.values))

    # glider1 metadata
    dss1_t0str = pd.to_datetime(dss1_t0).strftime('%Y-%m-%dT%H:%M')
    dss1_t1str = pd.to_datetime(dss1_t1).strftime('%Y-%m-%dT%H:%M')
    glat1 = np.round(np.nanmean(dss1.profile_lat.values), 4)
    glon1 = np.round(np.nanmean(dss1.profile_lon.values), 4)
    glider1_meta = f'{deploy1.split('-')[0]} profiles: {dss1_t0str} to {dss1_t1str}'

    # differences between glider and samples - distance and time
    distance1_meters = int(haversine(glat1, glon1, slat, slon))
    diff1_mins = int(np.round(abs(pytz.UTC.localize(dss1_t0) - pd.to_datetime(sample_time)).total_seconds() / 60))
    diff1_meta = f'Distance: {distance1_meters} meters'

    # SECOND GLIDER: subset glider data (10 profiles) at the beginning of the deployment
    n = 10
    profiletimes = np.unique(ds2.profile_time.values)
    ptimes = profiletimes[0:n]
    
    dss2 = ds2.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
    
    # if there's barely any pH data, grab the next(previous) 10 profiles
    if np.sum(~np.isnan(dss2.pH)) < 50:
        ptimes = profiletimes[n:n + 10]
        dss2 = ds2.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
        if np.sum(~np.isnan(dss2.pH)) < 50:
            ptimes = profiletimes[n + 10:n + 20]
            dss2 = ds2.sel(profile_time=slice(np.nanmin(ptimes), np.nanmax(ptimes)))
           
    dss2_t0 = pd.to_datetime(np.nanmin(dss2.time.values))
    dss2_t1 = pd.to_datetime(np.nanmax(dss2.time.values))

    # glider2 metadata
    dss2_t0str = pd.to_datetime(dss2_t0).strftime('%Y-%m-%dT%H:%M')
    dss2_t1str = pd.to_datetime(dss2_t1).strftime('%Y-%m-%dT%H:%M')
    glat2 = np.round(np.nanmean(dss2.profile_lat.values), 4)
    glon2 = np.round(np.nanmean(dss2.profile_lon.values), 4)
    glider2_meta = f'{deploy2.split('-')[0]} profiles: {dss2_t0str} to {dss2_t1str}'

    # differences between glider and samples - distance and time
    distance2_meters = int(haversine(glat2, glon2, slat, slon))
    diff2_mins = int(np.round(abs(pytz.UTC.localize(dss2_t0) - pd.to_datetime(sample_time)).total_seconds() / 60))
    diff2_meta = f'Distance: {distance2_meters} meters'

    # distance between gliders
    distance_gliders_meters = int(haversine(glat1, glon1, glat2, glon2))
    glider_mins = int(np.round(abs(pytz.UTC.localize(dss1_t0) - pytz.UTC.localize(dss2_t0)).total_seconds() / 60))

    # make a map of sampling locations
    extent = [-74.05, -73.7, 40.25, 40.45]
    
    kwargs = dict()
    kwargs['coast'] = 'full'
    kwargs['oceancolor'] = 'none'
    kwargs['decimal_degrees'] = True
    kwargs['bathymetry'] = True
    #kwargs['bathymetry_file'] = '/Users/garzio/Documents/rucool/bathymetry/GEBCO_2014_2D_-100.0_0.0_-10.0_50.0.nc'
    kwargs['bathymetry_method'] = 'topo_log'
    fig, ax = cplt.create(extent, **kwargs)

    ax.scatter(glon1, glat1, color='cyan', marker='.', ec='white', s=200, 
               transform=ccrs.PlateCarree(), zorder=10, label=f'{deploy1.split("-")[0]}')
    ax.scatter(glon2, glat2, color='#7AD151', marker='.', ec='white', s=200, 
               transform=ccrs.PlateCarree(), zorder=10, label=f'{deploy2.split("-")[0]}')
    ax.scatter(slon, slat, color='tab:orange', marker='*', ec='white', s=200,
               transform=ccrs.PlateCarree(), zorder=10, label='water samples')
    
    # ax.text(glon1 + .01, glat1 + .001, f'{deploy1.split("-")[0]}', color='white', fontsize=12, transform=ccrs.PlateCarree(), zorder=50)
    # ax.text(glon2 - .03, glat2 - .005, f'{deploy2.split("-")[0]}', color='white', fontsize=12, transform=ccrs.PlateCarree(), zorder=50)
    ax.text(glon1 + .001, glat1 + .004, f'{deploy1.split("-")[0]}', color='white', fontsize=12, transform=ccrs.PlateCarree(), zorder=50)
    ax.text(glon2 + .001, glat2 - .008, f'{deploy2.split("-")[0]}', color='white', fontsize=12, transform=ccrs.PlateCarree(), zorder=50)

    meta1 = f'{deploy1.split("-")[0]} vs water samples: {distance1_meters} m, {diff1_mins} min'
    meta2 = f'{deploy2.split("-")[0]} vs water samples: {distance2_meters} m, {diff2_mins} min'
    gmeta = f'{deploy1.split("-")[0]} vs {deploy2.split("-")[0]}: {distance_gliders_meters} m, {glider_mins} min'
    plt.title(f'{deploy1} and {deploy2}\n{meta1}\n{meta2}\n{gmeta}')
    plt.legend()
    sfilename = f'{deploy1}_{deploy2}_map.png'
    sfile = os.path.join(save_dir, sfilename)
    plt.savefig(sfile, dpi=200)
    plt.close()

    for pv in plt_vars:
        # get the discrete water sample data
        sample_depth = df_dr['depth']
        if pv == 'pH':
            sample = df_dr['pH_corrected']
        elif pv == 'salinity':
            sample = df_dr['salinity']
        elif pv == 'temperature':
            sample = df_dr['temperature']
        elif pv == 'chlorophyll_a':
            sample = np.repeat(np.nan, len(sample_depth))
        elif pv == 'total_alkalinity':
            sample = df_dr['TA']

        fig, ax = plt.subplots(figsize=(8, 10))

        # plot glider1 data
        ax.scatter(dss1[pv], dss1.depth_interpolated, c='tab:blue', s=15, label=f'{deploy1.split('-')[0]} {pv}')
        
        # plot glider2 data
        ax.scatter(dss2[pv], dss2.depth_interpolated, c='#7AD151', s=15, label=f'{deploy2.split('-')[0]} {pv}')

        if pv != 'chlorophyll_a':
            # plot water sample data
            ax.scatter(sample.astype(float), sample_depth.astype(float), c='tab:orange', ec='k', s=100,
                        label='water samples')
            
        if pv == 'pH':
            # plot values that fail QC
            fqc = df_dr.loc[df_dr['pH_flag'] >= 3]
            if len(fqc) > 0:
                ax.scatter(fqc['pH_corrected'].astype(float), fqc['depth'].astype(float), c='tab:orange', ec='k', s=200,
                            label='failed QC (removed)', marker='X')

        ax.legend()
        #plt.ylim(0, 16)
        #plt.xlim(xlims)
        ax.set_xlabel(pv)
        ax.invert_yaxis()
        ax.set_ylabel('Depth (m)')
        title = f'{deploy1} and {deploy2}\n{meta1}\n{meta2}\n{gmeta}'
        ax.set_title(title, fontsize=13)

        sfilename = f'deployment_comparison_{deploy1}_{deploy2}_{pv}.png'
        sfile = os.path.join(save_dir, sfilename)
        
        plt.savefig(sfile, dpi=300)
        plt.close()


if __name__ == '__main__':
    # ncfile1 = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/2025/ru39-20250716T1542/ncei_pH/ru39-20250716T1542-delayed.nc'
    # ncfile2 = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/2025/ru32-20250716T1541/ncei_pH/ru32-20250716T1541-delayed.nc'
    # save_dir = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/glider_pH_groundtruthing/RMI/paired_comparisons_ru39_ru32_20250716'
    ncfile1 = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/2026/ru40-20260731T1600/ncei_pH/ru40-20260731T1600-delayed.nc'
    ncfile2 = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/2026/ru34-20260731T1604/ncei_pH/ru34-20260731T1604-delayed.nc'
    save_dir = '/Users/lgarzio/Documents/rucool/Saba/gliderdata/glider_pH_groundtruthing/RMI/paired_comparisons_ru34_ru40_20260731'
    main(ncfile1, ncfile2, save_dir)
