test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara499 demo

serve:
	./bin/ara499 serve

grafico:
	./bin/ara499 grafico

assets:
	python3 tools/make_assets.py
