from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Collect YAML data files from the aksharamukha package so PyInstaller bundles them
datas = collect_data_files('aksharamukha', subdir='yaml')

# aksharamukha performs dynamic imports (ScriptMap.*). Ensure all submodules
# are collected so `import_module` calls work in the frozen app.
hiddenimports = collect_submodules('aksharamukha')
