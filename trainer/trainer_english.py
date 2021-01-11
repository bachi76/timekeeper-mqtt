import time

import textdistance as textdistance
from rich.prompt import Prompt
from rich import print

from trainer.balance import Balance
from trainer.quiz_base import QuizBase
from trainer.stats import Stat
import pandas as pd


class Trainer (QuizBase):
	def __init__(self):
		super(Trainer, self).__init__("English")

		self.name = "English"
		self.desc = "From breakfast to tea time!"

		# Google sheet: https://docs.google.com/spreadsheets/d/14C7Dj1O_VoCZTT_Znpylicgauvhi9EiHyRfn7HyETUQ/edit#gid=0
		self.voci_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRy2bwDvhaGCzlmOkQUAmEQq4Wu4YMzI2v-trlEE8vbIio1AIV00y-ow3R6Ke9e1rvXumFGRjo6i4ex/pub?output=tsv"

		self.questions_per_set = 10
		self.points_per_full_answer = 10
		self.points_per_half_answer = 5

		self.df_voci: pd.DataFrame = pd.DataFrame()

		self.balancer = Balance()
		self.persisted.append('balancer')


	def load_data(self):
		# Note: Google updates only every 5 mins
		self.df_voci = pd.read_csv(self.voci_url, sep="\t", header=None, index_col=0, names=["answer"])
		self.balancer.add(self.df_voci.index.tolist())


	def prepare_set(self, num):
		return self.df_voci.sample(n=min(num, self.df_voci.size))


	def run(self):
		self.load_data()
		df = self.prepare_set(self.questions_per_set)
		# TODO: Use the balacer instead

		start = time.time()
		points = 0
		correct = 0

		for row in df.itertuples():
			print("\n")
			answer = Prompt.ask(row.Index)

			if answer == row.answer:
				points += self.points_per_full_answer
				self.balancer.update(row.Index, self.points_per_full_answer)
				correct += 1
				print("[green]Korrekt.[/green]")

			else:
				similarity = textdistance.hamming.normalized_similarity(answer, row.answer)
				if similarity >= 0.75:
					print("[bold red]Oopsie, leider nicht ganz korrekt..[/bold red]")
				else:
					print("[bold red]Oopsie, leider falsch..[/bold red]")

				answer2 = Prompt.ask(row.Index + " ([blue]{}{}[/blue])".format(row.answer[0], (len(row.answer)-1) * "."))
				if answer2 == row.answer:
					points += self.points_per_half_answer
					self.balancer.update(row.Index, self.points_per_half_answer)
					correct += 0.5
					print("[green]Korrekt.[/green]")

				else:
					print("[red]Nope - die richtige Antwort lautet: [/red][blue bold]{}[/blue bold]".format(row.answer))
					time.sleep(3)

		used = round(time.time() - start)

		print()
		print("Zeit gebraucht: {}s".format(used))
		print("Richtige: [green]{}[/green] / Falsche: [red]{}[/red]".format(correct, df.size - correct))
		print("Zeit total: {}s".format(used))

		# TODO: Zeitbonus

		s = Stat(used, points)
		self.stats.add(s)
