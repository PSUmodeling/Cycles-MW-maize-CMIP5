# Cycles-MW-maize-CMIP5

Run Cycles Mid-West states county-level maize simulations driven by CMIP5 projections.

All the soil input files should be stored in the `input/soil` directory.
The weather files should be stored in the `input/weather` directory, managed in subdirectories named after models and rcps:
- The historical gridMET weather files should be stored in the `input/weather/gridMET` directory
- The future weather files should be stored in the `input/weather/[model]_rcp[rcp]` directory. For example, the bcc-csm1-1 model RCP 4.5 weather files should be stored in the `input/weather/bcc-csm1-1_rcp45` directory.

Use `sbatch ./submit_cycles.job` to submit the job.
