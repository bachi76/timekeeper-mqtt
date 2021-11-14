import time

import textdistance as textdistance
from rich.prompt import Prompt
from rich import print

from trainer import result
from trainer.balance import Balance
from trainer.quiz_base import QuizBase
from trainer.result import Result
from trainer.stats import Stat
import pandas as pd


class Trainer (QuizBase):
	def __init__(self):
		super(Trainer, self).__init__("Deutsch")

		# TODO: Make me a superklaas!

		self.name = "Deutsch"
		self.desc = "Vom Präteritum bis zum perfekten Futur."

		# Google sheet: https://docs.google.com/spreadsheets/d/1yBvLqBpEKY-BeLPukEQVJjYsb9cDKuvCiI41zuKbd7s/edit#gid=0
		self.questions_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQPxx1BTgxXKdHqqrTRPXrkYbmmO3CAtpHa_TFBJf0ipJVuWadsx2oTZkRYFrP8klwZzny6wfEGktAr/pub?gid=0&single=true&output=tsv"

		self.questions_per_set = 3
		self.points_per_full_answer = 10
		self.points_per_half_answer = 5

		self.df_questions: pd.DataFrame = pd.DataFrame()

		self.balancer = Balance()
		self.persisted.append('balancer')


	def load_data(self):
		# Note: Google updates only every 5 mins
		self.df_questions = pd.read_csv(self.questions_url, sep="\t", header=None, index_col=0, names=["answer"])
		self.balancer.add(self.df_questions.index.tolist())


	def get_next_question(self):
		""" Get the next question from balancer that has a current answer in the Google sheet. Restart session if we're out of questions. """

		while True:
			question = self.balancer.next()

			# If no more unique questions are left, start a new session
			if not question:
				self.balancer.start_session()
				question = self.balancer.next()

			if question in self.df_questions.index:
				break

		answer = self.df_questions.loc[question].answer

		return question, answer


	def run(self) -> Result:
		self.load_data()

		start = time.time()
		points = 0
		correct = 0

		# print("Scores so far:")
		# print(self.balancer.data)
		# print()

		self.balancer.start_session()

		for i in range(self.questions_per_set):
			question, answer = self.get_next_question()

			print("\n")
			try:
				response = Prompt.ask(question)
			except Exception as e:
				print("Autsch, ein techn. Problem mit der Frage:")
				print(question)
				print(e)
				continue

			if response == answer:
				points += self.points_per_full_answer
				self.balancer.update(question, self.points_per_full_answer)
				correct += 1
				print("[green]Korrekt.[/green]")

			else:
				similarity = textdistance.hamming.normalized_similarity(response, answer)
				if similarity >= 0.75:
					print("[bold red]Oopsie, leider nicht ganz korrekt..[/bold red]")
				else:
					print("[bold red]Oopsie, leider falsch..[/bold red]")

				response2 = Prompt.ask(question + " ([blue]{}{}[/blue])".format(answer[0], (len(answer)-1) * "."))
				if response2 == answer:
					points += self.points_per_half_answer
					self.balancer.update(question, self.points_per_half_answer)
					correct += 0.5
					print("[green]Korrekt.[/green]")

				else:
					print("[red]Nope - die richtige Antwort lautet: [/red][blue bold]{}[/blue bold]".format(answer))
					time.sleep(3)

		used = round(time.time() - start)

		print()
		print("Zeit gebraucht: {}s".format(used))
		print("Richtige: [green]{}[/green] / Falsche: [red]{}[/red]".format(correct, self.questions_per_set - correct))
		print("Zeit total: {}s".format(used))

		s = Stat(used, points)
		self.stats.add(s)
		self.balancer.end_session()

		return Result(
			name=self.name,
			questions=self.questions_per_set,
			correct=correct,
			time=used,
			points=points
		)
