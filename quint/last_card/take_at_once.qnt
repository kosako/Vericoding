// 1 手で取る。残りを確かめる所と、1 枚減らす所を分けない。
module take_at_once {
  /// 最初に山にある枚数。
  const CARDS: int
  pure val PEOPLE = Set("akira", "izumi")

  /// 山に残っている枚数。
  var stock: int
  /// 手札の枚数。
  var hands: str -> int

  action init = all {
    stock' = CARDS,
    hands' = PEOPLE.mapBy(_ => 0),
  }

  /// 残りがあることを確かめ、同じ手で 1 枚減らす。
  action take(person) = all {
    stock > 0,
    stock' = stock - 1,
    hands' = hands.setBy(person, cards => cards + 1),
  }

  /// 山が空で、取る途中の人もいなければ、何も起きない。
  action rest = all {
    stock <= 0,
    stock' = stock,
    hands' = hands,
  }

  action step = {
    nondet person = PEOPLE.oneOf()
    any { take(person), rest }
  }

  invariant stock_is_not_negative = stock >= 0
  invariant cards_add_up = stock + hands.get("akira") + hands.get("izumi") == CARDS

  /// 山が空になる手順があるかを見る。何もできない設計を見分けるためのもので、
  /// 必ず空になることや、全員が取り終えることは示さない。
  observation all_cards_taken = stock == 0
}

module take_at_once_1 { import take_at_once(CARDS = 1).* }
module take_at_once_19 { import take_at_once(CARDS = 19).* }
