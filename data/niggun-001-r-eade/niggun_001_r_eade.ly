\version "2.24.4"

\header {
  title = "Niggun 001 - Rabbi Eade"
  subtitle = "Jewish Chassidic Niggun heard from Rabbi Moshe Chaim Eade at Aish HaTorah"
  arranger = "Arranged by Amichai Andy Rosenbaum | Nissan 5785 / April 2025 | v03 | B''H"
  copyright = "Licensed under CC BY-NC-SA 4.0"
}

upperACommon = \relative c' {
  \mark \markup { "A1" }
  d8\( d16 d d d f8 e d | f2.\) |

  \mark \markup { "A2" }
  d8\( d16 d d d f8 e d | a4 d8 cis4.\) |

  \break
  
  \mark \markup { "A3" }
  d8\( d16 d d d f8 e d | g4 a8 bes4.\) |

  \mark \markup { "A4" }
  f4\( a8 e4 f16 e |
}

upperAFirst = \relative c'{
  d2.\)
}

upperASecond = \relative c'{
  d2~ 8\) d16 e
}

upperBOne = \relative c' {
  \mark \markup { "B1" }
  f8\( f16 e d8 g g16 f e8 |
  f8 f16 e d8 e d c\) |  
}

upperBTwo = \relative c' {
  \mark \markup { "B2" }
  d\( e f g f e16 g |
  f4. e4\) d16 e
}

upperBThree = \relative c' {
  \mark \markup { "B3" }
  c8\( bes a f' e f |
}

upperBCommon = \relative c' {
  \upperBOne
  \upperBTwo
  \break
  \upperBOne
  \upperBThree
}

upperBEndOne = \relative c' {
  d2~ 8\) d16 e
}

upperBEndTwo = \relative c' {
  d4. c8\) f g
}

upperBEndThree = \relative c' {
  d2. \tag #'midi \)
}

upperCCommon = \relative c' {
  \mark \markup { "C1" }
  a'4.\( d4. |
  a8 bes a g a g |
  f4 a8 c4.\) |

  \mark \markup { "C2" }
  a8\( bes a g c c |
  c8. bes16 a bes a4.\) |

  \break
  
  \mark \markup { "C3" }
  a8\( bes a g a g |
  f8 g8 f16 e d4.\) |

  \mark \markup { "C4" }
  d8\( e f g f e16 g |

}

upperCFirst = \relative c' {
  f4. e4\) f16 g |
}

upperCSecond = \relative c' {
  f4. e4\) d16 e |
}

upper = \relative c' {
  \clef treble
  \key d \minor
  \time 6/8
  \tempo 8 = 120

  \repeat volta 2 {
    \upperACommon
    \alternative {
      \upperAFirst
      \upperASecond
    }
  }
  
  \break

  \segnoMark 1
  \repeat volta 2 {
    \upperBCommon
    \alternative {
      \upperBEndOne
      \upperBEndTwo
    }
  }
  
  \tag #'print {
    \bar "||"
    \once \override Score.VoltaBracketSpanner.outside-staff-priority = ##f
    \set Score.repeatCommands = #'((volta "3."))
    \upperBEndThree
    \set Score.repeatCommands = #'((volta #f))
    \once \override Score.TextMark.direction = #DOWN
    \textEndMark \markup \italic "Fine"
    \bar ".|:-|."
  }

  \break
  
  \repeat volta 2 {
    \upperCCommon
    \alternative {
      \upperCFirst
      \upperCSecond
    }
  }

  \jump "D.S. al Fine"
  \tag #'midi { \upperBCommon \upperBEndThree }


}


% TODO: lower piano with chords

theScore = {
  \new PianoStaff <<
    \new Staff = upper { \set Staff.midiInstrument = #"clarinet" \new Voice = "singer" \upper  }
    % \new Staff = lower { \lower }
  >>
}

\score {
  \removeWithTag #'midi \theScore
  \layout { }
  % \midi { \context { \Score midiRepeatTypes #onlyRepeats } }
}

\score {
\unfoldRepeats {
  \transpose c' c  {
  \removeWithTag #'print \theScore
}
}
  \midi { }
}

