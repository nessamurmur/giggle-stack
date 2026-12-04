# Gleam and qcheck

The round-trip is [`generated_rows_round_trip_test`](https://github.com/nessamurmur/grow_assist/blob/17a79aa59cc914c836f80078bcbc4e3ee0e11ac2/test/readings_csv_test.gleam#L275) in `test/readings_csv_test.gleam` on `main` of [nessamurmur/grow_assist](https://github.com/nessamurmur/grow_assist). [`gleam.toml`](https://github.com/nessamurmur/grow_assist/blob/17a79aa59cc914c836f80078bcbc4e3ee0e11ac2/gleam.toml) on that commit depends on `qcheck` `>= 1.0.0 and < 2.0.0`. The calls below match qcheck 1.0.

## The law

A generated sheet of tent readings parses, renders, and parses again to the same rows. Where a sample has both a Fahrenheit value and a Celsius value, the row keeps Fahrenheit. An empty cell stays empty. A note is stored beside the measurements.

Those sentences use the words of the readings module. They do not name the scanner's private tokens.

## The generator

`sample_generator` builds one `Sample` with `qcheck.tuple6`. Each measurement is `qcheck.option_from` a `qcheck.bounded_int`. The note is an optional lowercase word. The generator never draws a raw line and throws it away.

The bounds in that generator are:

- Fahrenheit, 32 to 100
- Celsius, 10 to 40
- Humidity, 20 to 90
- ppfd, 0 to 1500
- Soil, 0 to 100

`ensure_known` sets humidity to 55 when every measurement is empty. The row then has one known column. `parse` requires that column. `sample_csv` writes a fixed header and one line per sample.

`generated_rows_round_trip_test` picks a length from 1 to 4, builds a list of that length, and runs a single `qcheck.given`. The property parses the sheet, renders the rows, and parses again. It asserts the second parse equals the first. It also checks each field against the sample. Fahrenheit wins when both units are present. A caller can check that rule without reading the scanner.

## Pin the seed when you copy it

That test calls `qcheck.given`, so it uses the default config. The default config does not fix the seed or the run count. Copy the generator and the law, and pin both:

```gleam
let config =
  qcheck.default_config()
  |> qcheck.with_seed(qcheck.seed(20261125))
  |> qcheck.with_test_count(100)

use samples <- qcheck.run(config, samples)
```

`qcheck.run` panics when an `assert` fails. It shrinks the sample, and it does not print a replay command. Put the seed and `100` in the panic message. Replay by running this same `qcheck.run` call.

Do not nest `qcheck.given` or `qcheck.run` to add another column. qcheck stops at `tuple6`. For a seventh field, put a `tuple2` inside the `tuple6`, or chain `qcheck.then`. Keep one generator and one `qcheck.run`.
