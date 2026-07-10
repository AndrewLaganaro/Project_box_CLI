PROJECT_NAME = project-box-cli

MAKEFLAGS += --no-print-directory
.SILENT:


# OS Initializatio
ifeq ($(OS),Windows_NT)
include Make/Gears/Windows_Gear.mk
$(eval $(value Windows_Config))
else
include Make/Gears/Linux_Gear.mk
$(eval $(value Linux_Config))
endif


.PHONY: Forge_box Drop_box Reforge_box Polish_box Glimpse_box Help


# 🔨 Forja a box no sistema (pipx install) + polimento
Forge_box:
	pipx install . || echo "⚠️  $(PROJECT_NAME) já instalado via pipx"
	echo
	$(MAKE) Polish_box

# 🗑️  Descarta a box do sistema (pipx uninstall)
Drop_box:
	pipx uninstall $(PROJECT_NAME)

# 🔥 Refunde a box (drop → forge → glimpse)
Reforge_box:
	$(Clear_cmd)
	$(MAKE) Drop_box
	$(MAKE) Forge_box
	$(MAKE) Glimpse_box

# ✨ Pole os resíduos de build (build/, *.egg-info)
Polish_box:
	$(Clean_cmd)
	echo "✅ Pastas build/ e *.egg-info removidas"

# 🔍 Espia a instalação (pipx list + which)
Glimpse_box:
	pipx list
	echo
	$(Which_cmd) || echo "ℹ️  Project_box instalado, mas ~/.local/bin nao esta no PATH — rode 'pipx ensurepath' e reabra o shell"

# 📋 Mostra esta ajuda
Help:
	$(Help_cmd)
