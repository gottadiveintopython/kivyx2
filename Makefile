test:
	env KCFG_GRAPHICS_MAXFPS=0 KIVYX_SWIPE_DISTANCE=100 python -m pytest ./tests

html:
	env KIVYX_SWIPE_DISTANCE=20 sphinx-build -b html ./sphinx ./docs

html_commit:
	sed --in-place '\|^/docs/$$|d' ./.gitignore
	git add ./.gitignore ./docs/* ./docs/.*
	git commit -m "Generate HTML"
