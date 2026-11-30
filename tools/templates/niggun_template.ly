\version "2.24.4"



\header {
  title = "Niggun {{ID}} - {{TITLE}}"
  subtitle = "{{SUBTITLE}}"
  subsubtitle = "Transliteration Style: Tehillat Hashem English"
%   subsubtitle = "Transliteration Style: Modern Israeli"
  % subsubtitle = "Transliteration Style: ArtScroll Ashkenazi"
  arranger = "Arranged by Amichai Andy Rosenbaum | {{DATE_HEBREW}} / {{DATE_GREGORIAN}} | v01 | B''H"
  copyright = "Licensed under CC BY-NC-SA 4.0"
}

upperA = \relative c' {
  \mark \markup { "A1" }
  % TODO: melody
  c4 d e f
  \break
  g1
}

% ======== %
% Sections %
% ======== %

sectionUpper = {
  \upperA
  \fine
}

% ===== %
% Parts %
% ===== %

myTempo = \tempo 4 = {{TEMPO}}

upper = {
  \clef treble
  \key {{KEY_TONIC}} \{{KEY_MODE}}
  \time {{TIME}}
  \myTempo

  \sectionUpper
}

upperMidi = \upper

% ==== %
% Text %
% ==== %

textA = \lyricmode {
  % TODO: lyrics (paste from words_th_en.txt)
}

% TODO: MI version

textAll = {
  \textA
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

\markup { \vspace #-2 }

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
  score-markup-spacing.basic-distance = #-3
  system-system-spacing.basic-distance = #10
  system-system-spacing.padding = #0.1
}

\score {
\unfoldRepeats {
  % \transpose c d {
    \theScoreMidi
  % }
}
  \midi {
  }
}

% TODO: words markup — generate with:
%   uv run --with fire python ../../tools/align_text.py words_en.txt words_he.txt
% and paste the output here.



% \markup {
%   \fill-line {
%     \line { \tiny "Text: TODO-source-url" }
%   }
% }
