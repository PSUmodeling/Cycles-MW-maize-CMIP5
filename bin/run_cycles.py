import argparse
import pandas as pd
from cycles import read_weather
from cycles import CyclesRunner
from pathlib import Path
from typing import Callable, TextIO
from config import BASELINE_SIMULATIONS, MW_STATES, CYCLES, SOIL_TEMPERATURE

def main(args: argparse.Namespace) -> None:
    baseline, rcp, model, no_till, test = args.baseline, args.rcp, args.model, args.nt, args.test
    start_year: int = 1979 if baseline else 2055
    end_year: int = 2024 if baseline else 2099
    simulation_file: Path = Path('./') / BASELINE_SIMULATIONS if baseline else f'{model}_rcp{rcp}_simulations.csv'
    summary_file: Path = Path('./') / f'baseline_{"nt" if no_till else "ct"}_summary.csv' if baseline else f'{model}_rcp{rcp}_{"nt" if no_till else "ct"}_summary.csv'

    # Generate simulation CO2 file
    if baseline is True:
        generate_co2_file('co2_historical.txt')
    else:
        generate_co2_file(f'co2_rcp{rcp}.txt')

    # Generate an operation file template
    generate_operation_template(baseline, no_till, start_year, end_year)

    # When running baseline simulations, use the existing simulation files. Otherwise, generate a simulation file
    if not baseline:
        generate_simulation_file(rcp, model, simulation_file, test)

    # Define control and operation parameters
    control_dict: Callable = lambda x: {
        'simulation_name': f'{x["GID"]}_{"nt" if no_till else "ct"}',
        'simulation_start_date': start_year,
        'simulation_end_date': end_year,
        'rotation_size': 1 if baseline else end_year - start_year + 1,
        'crop_file': 'AllCrops.crop',
        'operation_file': f'{x["GID"]}_{"nt" if no_till else "ct"}.operation',
        'soil_file': x['soil'] if baseline else f'{x["GID"]}_{"nt" if no_till else "ct"}_ss.soil',
        'weather_file': x['weather'],
        'automatic_nitrogen': 1,
        'daily_weather_out': 0,
        'daily_crop_out': 0,
        'daily_residue_out': 0,
        'daily_water_out': 1,
        'daily_nitrogen_out': 0,
        'daily_soil_carbon_out': 0,
        'daily_soil_lyr_cn_out': 1,
    }

    if baseline:
        operation_dict: Callable = lambda x: {
            'TD': x['planting_start'] - 1,
            'PD1': x['planting_start'],
            'PD2': x['planting_end'],
            'SOIL_TEMP': SOIL_TEMPERATURE,
            'CROP': f'MaizeRM.{x["RM"]}',
        }
    else:
        operation_dict: Callable = lambda x: {
            **{f'TD{year - start_year + 1}': int(x[f'{year}.planting_start']) - 1 for year in range(start_year, end_year + 1)},
            **{f'PD{year - start_year + 1}': int(x[f'{year}.planting_start']) for year in range(start_year, end_year + 1)},
            **{f'PDE{year - start_year + 1}': int(x[f'{year}.planting_end']) for year in range(start_year, end_year + 1)},
            'SOIL_TEMP': SOIL_TEMPERATURE,
            **{f'CROP{year - start_year + 1}': f'MaizeRM.{int(x[f"{year}.RM"])}' for year in range(start_year, end_year + 1)},
        }

    # Run all simulations with CyclesRunner
    df = pd.read_csv(
        simulation_file,
        comment='#',
    )
    if test: df = df.iloc[0:2]

    df['state'] = df['GID'].map(lambda x: int(x.split('.')[1]))
    df = df[df['state'].isin(MW_STATES)]
    print(df)

    cycles_runner: CyclesRunner = CyclesRunner(
        simulations=df,
        summary=summary_file,
        control_dict=control_dict,
        operation_template=f'./template/operation.template',
        operation_dict=operation_dict,
    )

    cycles_runner.run(
        CYCLES,
        options='-s' if baseline else '',
        rm_input=False,
        silence=True,
        rm_output=False,
    )


def generate_co2_file(fn: str) -> None:
    with open(Path('./input') / fn) as f:
        lines = f.readlines()

    with open(Path('./input') / 'co2.txt', 'w') as f:
        f.writelines(lines)


def write_to_operation_file(f: TextIO, operation_name: str, operation_dict: dict) -> None:
    f.write(operation_name.upper())
    f.write('\n')
    for key, value in operation_dict.items():
        f.write('%-20s %s\n' % (key.upper(), str(value)))
    f.write('\n')
    

def generate_operation_template(baseline: bool, no_till: bool, start_year: int, end_year: int) -> None:
    template_path = Path('template')
    template_path.mkdir(exist_ok=True)

    with open(template_path / 'operation.template', 'w') as f:
        for year in range(1, 2 if baseline else end_year - start_year + 2):
            write_to_operation_file(
                f,
                'tillage',
                {
                    'year': year,
                    'doy': '$TD' if baseline else f'$TD{year}',
                    'tool': 'KILL_CROP',
                    'depth': 0.0,
                    'soil_disturb_ratio': 0.0,
                    'mixing_efficiency': 0.0,
                    'crop_name': 'N/A',
                    'frac_thermal_time': 0.0,
                    'kill_efficiency': 0.0,
                }
            )

            if not no_till:
                write_to_operation_file(
                    f,
                    'tillage',
                    {
                        'year': year,
                        'doy': '$TD' if baseline else f'$TD{year}',
                        'tool': 'Plow_moldboard',
                        'depth': 0.2,
                        'soil_disturb_ratio': 29,
                        'mixing_efficiency': 0.8,
                        'crop_name': 'N/A',
                        'frac_thermal_time': 0.0,
                        'kill_efficiency': 0.0,
                    }
                )
                write_to_operation_file(
                    f,
                    'tillage',
                    {
                        'year': year,
                        'doy': '$TD' if baseline else f'$TD{year}',
                        'tool': 'Cultivator_field_6-12_in_sweeps',
                        'depth': 0.11,
                        'soil_disturb_ratio': 20,
                        'mixing_efficiency': 0.202386,
                        'crop_name': 'N/A',
                        'frac_thermal_time': 0.0,
                        'kill_efficiency': 0.0,
                    }
                )
                write_to_operation_file(
                    f,
                    'tillage',
                    {
                        'year': year,
                        'doy': '$TD' if baseline else f'$TD{year}',
                        'tool': 'Cultivator_field_6-12_in_sweeps',
                        'depth': 0.11,
                        'soil_disturb_ratio': 20,
                        'mixing_efficiency': 0.202386,
                        'crop_name': 'N/A',
                        'frac_thermal_time': 0.0,
                        'kill_efficiency': 0.0,
                    }
                )

            write_to_operation_file(
                f,
                'tillage',
                {
                    'year': year,
                    'doy': '$TD' if baseline else f'$TD{year}',
                    'tool': 'Planter_double_disk_opnr',
                    'depth': 0.065,
                    'soil_disturb_ratio': 5,
                    'mixing_efficiency': 0.071554,
                    'crop_name': 'N/A',
                    'frac_thermal_time': 0.0,
                    'kill_efficiency': 0.0,
                }
            )

            write_to_operation_file(
                f,
                'planting',
                {
                    'year': year,
                    'doy': '$PD1' if baseline else f'$PD{year}',
                    'end_doy': '$PD2' if baseline else f'$PDE{year}',
                    'max_smc': '1.05',
                    'min_smc': '0.5',   
                    'max_soil_temp': '-999',
                    'min_soil_temp': '$SOIL_TEMP',
                    'crop': '$CROP' if baseline else f'$CROP{year}',
                    'use_auto_irr': 0,
                    'use_auto_fert': 1,
                    'density': 1.0,
                    'clipping_start': 1,
                    'clipping_end': 366,
                }
            )
            
            write_to_operation_file(
                f,
                'planting',
                {
                    'year': year,
                    'doy': '+7',
                    'end_doy': '-999',
                    'max_smc': '-999',
                    'min_smc': '-999',   
                    'max_soil_temp': '-999',
                    'min_soil_temp': '-999',
                    'crop': 'WinterRye',
                    'use_auto_irr': 0,
                    'use_auto_fert': 0,
                    'density': 1.0,
                    'clipping_start': 1,
                    'clipping_end': 366,
                }
            )
            

def _select_rm(thermal_time: pd.DataFrame | pd.Series) -> int:
    relative_maturity_groups = {
        115: 2425.0,
        110: 2300.0,
        105: 2175.0,
        100: 2050.0,
        95: 1925.0,
        90: 1800.0,
        85: 1675.0,
        80: 1550.0,
        75: 1425.0,
        70: 1300.0,
    }

    total_thermal_time = thermal_time.squeeze().sum()   # squeeze() converts single column DataFrame to Series

    return min(relative_maturity_groups.items(), key=lambda x: abs(total_thermal_time * 0.85 - x[1]))[0]


def select_relative_maturity_groups(fn: str, planting_temperature: float, planting_end: int, planting_start: int) -> dict:
    try:
        weather = read_weather(f'input/{fn}')
    except:
        return None

    weather['temperature'] = 0.5 * (weather['TX'] + weather['TN'])
    weather['thermal_time'] = weather['temperature'].map(lambda x: 0.0 if x < 6.0 else x - 6.0)

    s = weather[['YEAR', 'thermal_time']].groupby('YEAR').agg(_select_rm)
    s1 = s.rename(index=lambda y: f'{y}.RM').to_dict()['thermal_time']

    weather['temperature'] = weather['temperature'].rolling(window=21).mean()
    weather['temperature'] = weather['temperature'].rolling(window=7, center=False).mean()
    valid_days = weather[weather['temperature'] >= planting_temperature]
    s2 = valid_days.groupby('YEAR')['DOY'].min().rename(index=lambda y: f'{y}.planting_start').to_dict()
    s3 = (valid_days.groupby('YEAR')['DOY'].min() + planting_end - planting_start).rename(index=lambda y: f'{y}.planting_end').to_dict()

    return s1 | s2 | s3


def generate_simulation_file(rcp: int, model: str, simulation_file: Path, test: bool) -> None:
    df = pd.read_csv(
        Path('./') / BASELINE_SIMULATIONS,
        comment='#',
        #usecols=['GID', 'Weather'],
    )

    if test: df = df.iloc[0:2]

    df['weather'] = df['weather'].map(lambda x: f'weather/{model}_rcp{rcp}/{x.split("/")[-1].replace("gridMET", f"macav2metdata_{model}_rcp{rcp}")}')
    expanded_data = df.apply(lambda x: select_relative_maturity_groups(x['weather'], x['planting_temperature'], x['planting_end'], x['planting_start']), axis=1, result_type='expand')
    df = df.drop(columns=['planting_start', 'planting_end', 'RM'])  # drop columns that are not needed for future simulations
    df = pd.concat([df, expanded_data], axis=1)

    df.to_csv(simulation_file, index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run batch Cycles simulations for CMIP5 scenarios')
    parser.add_argument(
        '--baseline',
        action='store_true',
        help='Run historical baseline',
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run a test run',
    )
    parser.add_argument(
        '--nt',
        action='store_true',
        help='No-till',
    )
    parser.add_argument(
        '--rcp',
        type=int,
        choices=[45, 85],
        help='RCP',
    )
    parser.add_argument(
        '--model',
        type=str,
        choices=[
            'bcc-csm1-1',
            'bcc-csm1-1-m',
            'BNU-ESM',
            'CanESM2',
            'CCSM4',
            'CNRM-CM5',
            'CSIRO-Mk3-6-0',
            'GFDL-ESM2G',
            'GFDL-ESM2M',
            'HadGEM2-CC365',
            'HadGEM2-ES365',
            'inmcm4',
            'IPSL-CM5A-LR',
            'IPSL-CM5A-MR',
            'IPSL-CM5B-LR',
            'MIROC5',
            'MIROC-ESM',
            'MIROC-ESM-CHEM',
            'MRI-CGCM3',
            'NorESM1-M',
        ],
        help='CMIP5 model',
    )

    args = parser.parse_args()

    if args.baseline:
        args.rcp = None
        args.model = None
    else:
        if args.rcp is None or args.model is None:
            raise ValueError('RCP and model must be provided when running a future scenario simulation')

    main(args)
