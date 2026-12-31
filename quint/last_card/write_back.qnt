// 見た枚数から書き戻す。山の枚数を、見た枚数から 1 を引いた数に書き換える。
module write_back {
  /// 最初に山にある枚数。
  const CARDS: int
  pure val PEOPLE = Set("akira", "izumi")

  /// 山に残っている枚数。
  var stock: int
  /// 手札の枚数。
  var hands: str -> int
  /// 残りを見たときの枚数。まだ見ていなければ 0。
  var seen: str -> int

  action init = all {
    stock' = CARDS,
    hands' = PEOPLE.mapBy(_ => 0),
    seen' = PEOPLE.mapBy(_ => 0),
  }

  /// 残りを見る。1 枚以上あれば、次の手で取る。
  action look(person) = all {
    seen.get(person) == 0,
    stock > 0,
    seen' = seen.set(person, stock),
    stock' = stock,
    hands' = hands,
  }

  /// 山の枚数を、見た枚数から 1 を引いた数に書き換える。
  action take(person) = all {
    seen.get(person) > 0,
    stock' = seen.get(person) - 1,
    hands' = hands.setBy(person, cards => cards + 1),
    seen' = seen.set(person, 0),
  }

  /// 山が空で、取る途中の人もいなければ、何も起きない。
  action rest = all {
    stock <= 0,
    PEOPLE.forall(person => seen.get(person) == 0),
    stock' = stock,
    hands' = hands,
    seen' = seen,
  }

  action step = {
    nondet person = PEOPLE.oneOf()
    any { look(person), take(person), rest }
  }

  invariant stock_is_not_negative = stock >= 0
  invariant cards_add_up = stock + hands.get("akira") + hands.get("izumi") == CARDS

  /// 山が空になる手順があるかを見る。何もできない設計を見分けるためのもので、
  /// 必ず空になることや、全員が取り終えることは示さない。
  observation all_cards_taken = stock == 0
}

module write_back_1 { import write_back(CARDS = 1).* }
module write_back_19 { import write_back(CARDS = 19).* }
