import logging
import logging as log
import pickle
from trainer.result import Result
from trainer.stats import Stats


class QuizBase:
	def __init__(self, key):
		self.name = ''
		self.key = key
		self.desc = ''

		self.stats = Stats()
		self.logger = logging.getLogger(self.key)
		self.data_file = "trainer/data/" + self.key + ".pickle"

		# The list of attributes that should be persisted to disk (pickled)
		self.persisted = ['stats']


	def run(self) -> Result:
		""" Entry point, overwrite in subclasses"""
		log.debug('Superclass run')
		return None


	def load(self):
		""" Load (and overwrite existing) persisted attribs from disk """
		persisted = {}
		try:
			persisted = pickle.load(open(self.data_file, "rb"))
			self.logger.debug("Loaded persisted attributes from " + self.data_file)

		except Exception:
			self.logger.debug("No persisted attributes found for " + self.__class__.__name__)

		# Overwrite attribs set in __init__ with those persisted
		self.__dict__.update(persisted)
		self.on_load()


	def persist(self):
		""" Persist all attributes listed in self.persisted """
		self.on_persist()

		# Persist only the attribs defined in self.persisted
		persist = {k: self.__dict__.get(k) for k in self.__dict__ if k in self.persisted}

		try:
			pickle.dump(persist, open(self.data_file, "wb+"))
		except Exception as e:
			self.logger.error("Could not persist to " + self.data_file, e, stack_info=True)


	def on_persist(self):
		"""Called before persisting data"""
		pass


	def on_load(self):
		"""Called after persisted data was loaded"""
		pass
