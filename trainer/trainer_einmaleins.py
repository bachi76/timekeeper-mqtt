import random
import time

from rich.prompt import IntPrompt
from rich import print

from trainer.quiz_base import QuizBase
from trainer.stats import Stats, Stat


class Trainer (QuizBase):
	def __init__(self):
		super(Trainer, self).__init__()

		self.name = "Einmaleins"
		self.desc = "Schöne ganze Reihen"

		self.series = [3, 4, 6, 7, 8, 9, 11, 12]
		self.runs = 1
		self.up_to = 12
		self.random = False
		self.error_penalty = 5

	def run(self):

		start = time.time()
		errors = 0

		for r in range(0, self.runs):
			b = random.choice(self.series)
			for a in range(1, self.up_to + 1):
				r = 0
				while r != a * b:
					r = IntPrompt.ask("{} x {} = ".format(a, b))

					if r != a * b:
						print("[bold red]Oopsie, leider falsch..[/bold red]")
						errors += 1

		used = round(time.time() - start)
		penalty = errors * self.error_penalty
		total = used + penalty

		print()
		print("Zeit gebraucht: {}s".format(used))
		print("Fehler: {} -> +{}s".format(errors, penalty))
		print("Zeit total: {}s".format(total))

		points = max(75 - total, 0)  # Fixme machwasschlaues..
		s = Stat(total, points)
		self.stats.add(s)


