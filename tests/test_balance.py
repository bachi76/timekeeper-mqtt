from trainer.balance import Balance


def test_balance_next():
	b = Balance()
	b.add([1, 2, 3])

	b.update(1, 1)
	b.update(2, 2)
	b.update(3, 3)

	assert b.next() == 1
	assert b.next(exclude=[1]) == 2
	b.update(1, 3)
	assert b.next() == 2
	assert b.next(exclude=[2, 3]) == 1



