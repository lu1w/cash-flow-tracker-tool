.PHONY: hi, init  
# Phony targets are considered "always out of date", thus `make` will ‌always execute the recipe 
# regardless of whether a file with the same name exists or when it was last modified.
# This is used to represent a special kind of target that ‌does not represent a real file‌; instead, 
# it represents an ‌action‌ or a ‌command sequence‌ that you want make to execute.

hi: 
	@echo "Welcome to cash-flow trakcer tool!"

init:
	uv sync
	uv run pre-commit install
	@echo "Setup complete!"