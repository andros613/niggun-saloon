\version "2.24.4"



\header {
  title = "Niggun 029 - Didan Natzach"
  subtitle = "Jewish Folk Song"
  subsubtitle = "Transliteration Style: Tehillat Hashem English"
%   subsubtitle = "Transliteration Style: Modern Israeli"
  % subsubtitle = "Transliteration Style: ArtScroll Ashkenazi"
  arranger = "Arranged by Amichai Andy Rosenbaum | Teves 5787 / December 2026 | v01 | B''H"
  copyright = "Licensed under CC BY-NC-SA 4.0"
}

upperA = \relative c' {
  \mark \markup { "A1" }
  | c8 e g e f d e c
  | c8 e g e f d g4
  \break
  \mark \markup { "A2" }
  | c,8 e g e f d e c
  | c8 e g e f d c4
}

upperB = \relative c' {
  \mark \markup { "B1" }
  | d4 d d d
  | r8 f8 d f e8. d16 c4
  \break
  \mark \markup { "B1" }
  | d4 d d d
  | r8 f8 d f e8. d16 c4
}

% ======== %
% Sections %
% ======== %

sectionUpper = {
  \repeat segno 3 {
    \upperA
    \volta 3 \fine
    \volta 1,2 \upperB
  }
}

% ===== %
% Parts %
% ===== %

myTempo = \tempo 4 = 120

upper = {
  \clef treble
  \key c \major
  \time 4/4
  \myTempo

  \sectionUpper
}

upperMidi = \upper

% ==== %
% Text %
% ==== %

textAHalf = \lyricmode {
  Yai- dai- dai- dai-
  dai- dai- dai- dai-
  
  Yai- dai- dai- dai-
  dai- dai- dai
}

textA = {
  \textAHalf
  \textAHalf  
}

textBHalf = \lyricmode {
  Di- dan no̞- tzach
  Yai- dai- dai-
  dai- dai- dai
  % TODO: lyrics (paste from words_th_en.txt)
}

textB = {
  \textBHalf
  \textBHalf  
}

% TODO: MI version

textAll = {
  \textA
  \textB
}

textAllMI = {
  % TODO: MI version
}

% ====== %
% Staves %
% ====== %

bodyVoice = \new Voice = "body" \upper

bodyVoiceMidi = \new Voice = "body" \upperMidi

staffUpper = \new Staff = upper {
  \set Staff.midiInstrument = #"cello" \bodyVoice
}

staffUpperMidi = \new Staff = upper {
  \set Staff.midiInstrument = #"cello" \bodyVoiceMidi
}

staffLyrics = \new Lyrics \with {
  alignBelowContext = "upper"
  \override VerticalAxisGroup.remove-empty = ##t
} \lyricsto "body" {
  \textAll
%   \textAllMI
}

theScore = {
  \new PianoStaff <<
    \staffUpper
    \staffLyrics
  >>
}

theScoreMidi = {
  \new PianoStaff <<
    \staffUpperMidi
  >>
}

% \markup { \vspace #-2 }

\score {
  % \transpose c d {
    \theScore
  % }
  \layout {
    ragged-last = ##f
    \context {
      \Lyrics
      \override LyricText.font-name = #"Garamond"
    }
 }
}


\paper {
%   score-markup-spacing.bo̞sic-distance = #-3
%   system-system-spacing.bo̞sic-distance = #10
%   system-system-spacing.padding = #0.1
}

\score {
\unfoldRepeats {
  \transpose c' c  {
  \theScoreMidi
  }
}
  \midi {
  }
}


\markup {
  \line {
    \hspace #45
    \column {
      \line { Our side }
      \vspace #0.5
      \line { will win }
      \vspace #0.5
    }
    \hspace #2
    \column {
      \right-align {
        \fontsize #1.5 {
          \line { דִידַן }
          \vspace #0.5
          \line { נָצַח }
          \vspace #0.5
        }
      }
    }
  }
}



\markup {
  \vspace #20
}


\markup {
  \fill-line {
    \line { \small "Video 1: https://www.chabad.org/therebbe/livingtorah/player_cdo/aid/213521/jewish/Didan-Notzach.htm" }
  }
}

\markup {
  \vspace #1
}

\markup {
  \fill-line {
    \line { \small "Video 2: https://www.chabad.org/therebbe/livingtorah/player_cdo/aid/604934/jewish/Didan-Notzach.htm" }
  }
}

\markup {
  \vspace #1
}

\markup {
  \fill-line {
    \line { \small "Video 3: https://www.chabad.org/therebbe/livingtorah/player_cdo/aid/343055/jewish/Didan-Notzach.htm" }
  }
}
