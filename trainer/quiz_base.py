import logging as log

from trainer.stats import Stats


class QuizBase:
	def __init__(self):
		self.name = ''
		self.desc = ''
		self.stats = Stats()

	def run(self):
		log.debug('Superclass run')
