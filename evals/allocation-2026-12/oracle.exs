# Count the recipients who outrank each share directly, without sorting.
defmodule Check do
  def expected(n, ws, cur) do
    total = Enum.sum(ws)
    parts = Enum.map(ws, &div(abs(n) * &1, total))
    left = abs(n) - Enum.sum(parts)
    remainders = Enum.with_index(Enum.map(ws, &rem(abs(n) * &1, total)))
    for {r, i} <- remainders do
      ahead = Enum.count(remainders, fn {s, j} -> s > r or (s == r and j < i) end)
      amount = Enum.at(parts, i) + if(ahead < left, do: 1, else: 0)
      Money.new(if(n < 0, do: -amount, else: amount), cur)
    end
  end
  def weights(0), do: [[]]
  def weights(k), do: for(a <- 1..4, tail <- weights(k - 1), do: [a | tail])
end
values = Enum.to_list(-10..10) ++ [9007199254740993, -9007199254740993]
rows = for n <- values, size <- 1..3, ws <- Check.weights(size), cur <- [:USD, :EUR] do
  amount = Money.new(n, cur)
  expected = Check.expected(n, ws, cur)
  ^expected = Money.allocate(amount, ws)
  ^expected = Money.allocate(amount, Enum.map(ws, &(&1 * 7)))
  :ok
end
invalid = [[], [1,0], [1,-1], [0.2], ["2"], nil, 1, [1 | 2]]
for ws <- invalid do
  try do
    Money.allocate(Money.new(10, :USD), ws)
    raise "accepted invalid input"
  rescue
    ArgumentError -> :ok
  end
end
IO.inspect(Money.allocate(Money.new(5, :USD), [2,1]), label: "5 split by [2,1]")
IO.puts("#{length(rows)} allocations + #{length(rows)} scaled weights + #{length(invalid)} invalid inputs passed")
