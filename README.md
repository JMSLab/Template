## JMSLab Template

A template for research projects developed by JMSLab.

### Prerequisites

- A Python distribution (for example, [Anaconda](https://www.anaconda.com/products/individual) or [CPython](https://www.python.org/downloads/))
    - We use Python to run [SCons](https://scons.org); custom SCons builders are also written in Python.
    - You will need to install the dependencies in `source/lib/requirements.txt` (including SCons). See [quick start](#quick-start) below.
- [git](https://git-scm.com/downloads) for version control.
    - And [git-lfs](https://git-lfs.github.com/) for versioning large files.
- [LyX](https://www.lyx.org/Download) for writing documents.
- A TeX distribution (for example, [TeX Live](https://www.tug.org/texlive/) or [MiKTeX](https://miktex.org/)) for compiling documents.

In addition, each project may use other specialized tools. For the working example in this template, install:

- [R](https://www.r-project.org/)
- [Stata SE/MP](https://www.stata.com/install-guide/)
- [Matlab](https://www.mathworks.com/help/install/install-products.html)

### Repository structure

- `source/` contains source scripts and (small) raw data.

    - `source/lib/` contains code shared across the project: the `JMSLab` package (SCons builders, plus helpers such as `autofill` and `tablefill`), `SaveData.py` for saving datasets, and the requirements files.

- `output/` and `datastore/` should mimic the folder structure in `source/`.

    - For instance, the code in `source/analysis/plots/` saves output to `output/analysis/plots/`.

    - `datastore/` is not under version control; a project's large files are stored here. See [here](https://drive.google.com/drive/folders/1b3UeaAYbtOk67qyniBGLLqkVIHE4xSvy?usp=sharing) for an example designed to work with this template.

    - With the exception of large raw files, every file in these folders is produced by `source/`.

    - Files tracked by git-lfs are ignored in `output/` because [git-lfs files are not permitted in a template repository](https://github.community/t/lfs-support-for-template-repos/122449).

- `temp/` is not under version control; create the folder after cloning the repository.  `temp/` may be used by scripts to store temporary or intermediate files (though some projects may not need it).

- `log/` is not under version control; SCons builders write full per-script build logs there, mirroring `source/`. The root `sconstruct.log` remains the top-level build log.

- `docs/` contains additional documentation on our principles, workflow, storage, and production; see [./docs/readme.md](./docs/readme.md).

- _Issue folders_: When working on issue branches, you may create an issue folder at the top of the directory under version control (`./issue`).

    - Code and (small) deliverables related to the issue are organized inside the issue folder. See [this example](https://github.com/JMSLab/Template/blob/05337cfa4a50ecfeda56afbdd295378d8e071a39/issue10_readme).

    - The issue folder should be deleted after the issue is resolved and is not merged into the main branch.

- `/.github` defines workflows for [github actions](https://docs.github.com/en/actions). We recommend disabling these by default when creating a private repository.

### Quick start

1. Open the command-line and clone the repository. For example,

    ```
    git clone https://github.com/JMSLab/Template ProjectName
    cd ProjectName
    ```

2. Create a symbolic link called `datastore` to _a local copy_ of the project's datastore, if one exists for the project (e.g. a Dropbox or Google Drive folder).

    - Do _not_ link a "live" copy of the datastore (i.e. one that is synchronized to the internet). Work with a local, off-line copy before modifying the live copy;  otherwise the data may get unintentionally overwritten for everyone using the datastore.

3. Create an isolated Python environment and install the dependencies listed in `source/lib/requirements.txt`.

   - For example, you can use:
     - separate tools for environment and package management, such as `venv` + `pip`
     - an integrated tool, such as `conda` or `uv`

    - Requirements for other languages, should there be any, will be found in `source/lib/requirements.{ext}` with `{ext}` equal to `do` (Stata), `r` (R), `m` (Matlab), and so on.

4. Make sure that all the required program executables are in your system's path.

    - The default names that SCons assumes for the programs are in `source/lib/JMSLab/builders/executables.yml`.

    - To have SCons use a custom executable name or path, define a command-line (environment) variable named `JMSLAB_EXE_PROGRAM`. e.g. On Windows, `SET JMSLAB_EXE_STATA=StataSE.exe` or `SET JMSLAB_EXE_STATA=C:\Program Files (x86)\Stata16\StataSE.exe`.

5. To compile the project, open the command-line and run `scons` from the project's root folder.

    - To run a given script or create a given file, run `scons path/to/script_or_file`; this will recursively run all the dependencies required to run the script or create the file.  e.g.  `scons output/derived/wb_clean/gdp_education.csv`.

    - For a faster, lower-fidelity build for development, run `scons --mode=dev`. SCons passes the mode to each python script as a command-line argument; the script reads its TOML config and merges in the `[dev]` overrides when the mode is `dev` (see `source/derived/wb_clean/wb_clean.toml` and `source/derived/wb_clean/build.py` for an example).

### SConscript files

In order to integrate a new script into the SCons build, you need to modify the SConscript file in the corresponding `source/` sub-folder.  For example, to add `source/derived/wb_clean/build_panel.do` to the SCons build, add an entry to `source/derived/SConscript`. In this case:

```python
target = ['#output/derived/wb_clean/gdp_education_panel.csv']
source = ['#source/derived/wb_clean/build_panel.do',
          '#datastore/raw/world_bank/orig/API_NY.GDP.PCAP.CD_DS2_en_csv_v2_1740213.csv',
          '#datastore/raw/world_bank/orig/API_SE.XPD.TOTL.GD.ZS_DS2_en_csv_v2_1740282.csv']
env.Stata(target, source)
```

- `target` is a list with all of the files produced by the script.

    - Build logs are not listed as SCons targets. Builder output is written automatically to `log/.../<script>.log`.
    - Logs from the usage of SaveData to save dataframes in Python are listed as SCons targets.

- `source` is a list with the script's name and all of the files used as input; the script _must_ be the first element of the list.

- `env.Stata` is the Stata builder provided in `source/lib/JMSLab/builders`; this is imported and saved as part of the `env` object in the `SConstruct` file at the root of the project.

- For tips on batch-specifying targets and sources, see [./docs/batch_specifying.md](./docs/batch_specifying.md).

### Automation

The repository is prebuilt with some automated testing using [Github Actions](./.github).

To run all tests, add `[run-actions-all]` to a commit message or type `/run-actions-all` in a comment.

To run a particular test, type `/run-actions-NAMEOFTEST` in a comment (e.g., `/run-actions-log` to run [this test](./.github/checks/check_log_failures.py); see [commands](./.github/checks/checks.json) for others).

### Citations and expectations for usage

This template is based on [gslab-econ/Template/v4.1.3](https://github.com/gslab-econ/template/releases/tag/4.1.3) and [gslab-python/v4.1.4](https://github.com/gslab-econ/gslab_python/releases/tag/v4.1.4).

It was designed for use in JMSLab. You are welcome to use it in your own research, as long as you (i) [let us know](https://github.com/JMSLab/Template/issues/53) that you plan to do this and (ii) agree to help maintain the template in the future.

### Use in reproducible research

A research repository based on this template was used successfully in a first-try replication by a third party contracted to the American Economic Association in June 2022.
