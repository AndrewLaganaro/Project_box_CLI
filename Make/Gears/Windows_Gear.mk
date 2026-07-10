define Windows_Config
Clear_cmd = cls
Clean_cmd = powershell -NoProfile -Command "Remove-Item -Recurse -Force build, *.egg-info -ErrorAction SilentlyContinue"
Which_cmd = where Project_box_cli
Help_cmd  = type Make\Info\Box_help.txt
endef
