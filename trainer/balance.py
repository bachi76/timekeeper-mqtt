import random

class Balance:
	def __init__(self, elements=[]):
		self.data = {}
		self.add(elements)

	def add(self, new_elements: list):
		""" Add new elements/questions to be balanced """
		for e in new_elements:
			if e not in self.data:
				self.data[e] = 0


	def update(self, key, points):
		""" Update the points for an existing (or add a new) element """
		if key in self.data:
			self.data[key] += points
		else:
			self.data[key] = points


	def next(self, exclude=[]):
		""" Get the element with the lowest points (and not in th exclude list """
		d = [d for d in self.data.keys() if d not in exclude]
		random.shuffle(d)

		if len(d) < 1:
			raise ValueError("No data left to select from!")

		# print(self.data)
		return min(d, key=(lambda k: self.data[k]))
