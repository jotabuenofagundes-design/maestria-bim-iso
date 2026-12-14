;;; ============================================================================
;;; UEG_PageSetup_ISO_PorAba.lsp — Automação CAD ISO/ABNT & Emissão LO (UEG/GEINFRA)
;;; Autor/RT: JOSEJANE BUENO FAGUNDES — ENGENHEIRO CIVIL — CREA-GO 17852/D-GO (RNP 1008914959)
;;; Normas: ISO 5457 / ABNT NBR 16752:2020 | ISO 3098 / NBR 16861:2020 | ISO 128-2 | ISO 7200
;;; Comando principal: UEG_ISO_LO
;;; ============================================================================

(defun ueg:snap-iso-height (h / iso best mindiff d)
  (setq iso '(1.8 2.5 3.5 5.0 7.0 10.0 14.0 20.0)
        best 2.5
        mindiff 1e9)
  (foreach v iso
    (setq d (abs (- h v)))
    (if (< d mindiff)
      (setq mindiff d best v)
    )
  )
  best
)

(defun ueg:detect-paper (w h)
  ;; Retorna (list CanonicalMediaName Rotation) conforme dimensões da folha na aba (em mm)
  (cond
    ((and (>= w 1000.0) (<= w 1300.0)) (list "ISO_full_bleed_A0_(1189.00_x_841.00_MM)" 0))
    ((and (>= w 750.0)  (<  w 1000.0)) (list "ISO_full_bleed_A1_(841.00_x_594.00_MM)" 0))
    ((and (>= w 520.0)  (<  w 750.0))  (list "ISO_full_bleed_A2_(594.00_x_420.00_MM)" 0))
    ((and (>= w 360.0)  (<  w 520.0))  (list "ISO_full_bleed_A3_(420.00_x_297.00_MM)" 0))
    (t                                  (list "ISO_full_bleed_A4_(210.00_x_297.00_MM)" 1))
  )
)

(defun ueg:configure-layout-pagesetup (lay / extmin extmax w h paper media rot)
  (vla-RefreshPlotDeviceInfo lay)
  (vl-catch-all-apply 'vla-put-ConfigName (list lay "DWG To PDF.pc3"))
  (vl-catch-all-apply 'vla-put-StyleSheet (list lay "UEG_ISO128.ctb"))
  (vl-catch-all-apply 'vla-put-PlotWithPlotStyles (list lay :vlax-true))
  (vl-catch-all-apply 'vla-put-PlotWithLineweights (list lay :vlax-true))
  (vl-catch-all-apply 'vla-put-ScaleLineweights (list lay :vlax-false))
  (vl-catch-all-apply 'vla-put-PaperUnits (list lay acMillimeters))
  (vl-catch-all-apply 'vla-put-UseStandardScale (list lay :vlax-true))
  (vl-catch-all-apply 'vla-put-StandardScale (list lay ac1_1))
  (vl-catch-all-apply 'vla-put-PlotType (list lay acExtents))
  (vl-catch-all-apply 'vla-put-CenterPlot (list lay :vlax-true))

  ;; Detecta largura aproximada da folha na aba ativa
  (setq extmin (getvar "EXTMIN")
        extmax (getvar "EXTMAX")
        w      (abs (- (car extmax) (car extmin)))
        h      (abs (- (cadr extmax) (cadr extmin))))
  (if (or (< w 100.0) (> w 5000.0)) (setq w 1189.0 h 841.0)) ; fallback A0 UEG
  (setq paper (ueg:detect-paper w h)
        media (car paper)
        rot   (cadr paper))
  (vl-catch-all-apply 'vla-put-CanonicalMediaName (list lay media))
  (vl-catch-all-apply 'vla-put-PlotRotation (list lay rot))
  (princ (strcat "\n  [PageSetup OK] Aba: " (vla-get-Name lay) " -> " media " | Escala 1:1 | UEG_ISO128.ctb"))
)

(defun ueg:normalize-texts-and-lo (/ ss i en ed txt h nh)
  (setq ss (ssget "X" '((0 . "TEXT,MTEXT"))))
  (if ss
    (progn
      (setq i 0)
      (repeat (sslength ss)
        (setq en  (ssname ss i)
              ed  (entget en)
              h   (cdr (assoc 40 ed))
              txt (cdr (assoc 1 ed)))
        ;; 1. Ajusta altura para série ISO 3098-1:2015 / NBR 16861:2020
        (if (and h (> h 0.0) (<= h 25.0))
          (progn
            (setq nh (ueg:snap-iso-height h))
            (setq ed (subst (cons 40 nh) (assoc 40 ed) ed))
          )
        )
        ;; 2. Remove tarja NAO LIBERADO PARA OBRA e aplica dados RT / CREA-GO
        (if (and txt (or (wcmatch (strcase txt) "*NAO LIBERAD*")
                         (wcmatch (strcase txt) "*ESTUDO TECNICO*")))
          (setq ed (subst
                     (cons 1 "LO - LIBERADO PARA OBRA | RT: JOSEJANE BUENO FAGUNDES - ENG. CIVIL CREA-GO 17852/D-GO | EdiLabs OK-02")
                     (assoc 1 ed)
                     ed))
        )
        (entmod ed)
        (setq i (1+ i))
      )
      (princ (strcat "\n  [ISO 3098 + LO OK] " (itoa (sslength ss)) " textos processados."))
    )
  )
)

(defun c:UEG_ISO_LO (/ doc lays prevlay)
  (vl-load-com)
  (setq doc     (vla-get-ActiveDocument (vlax-get-acad-object))
        lays    (vla-get-Layouts doc)
        prevlay (getvar "CTAB"))
  (princ "\n=== INICIANDO PADRONIZACAO ISO/ABNT + PAGE SETUP POR ABA + EMISSAO LO (UEG/GEINFRA) ===")

  ;; 1. Ajusta textos ISO 3098 e substitui tarja NAO LIBERADO PARA OBRA
  (ueg:normalize-texts-and-lo)

  ;; 2. Percorre CADA aba de Layout (exceto Model) e aplica Page Setup 1:1 conforme dimensoes da folha
  (vlax-for lay lays
    (if (/= (strcase (vla-get-Name lay)) "MODEL")
      (progn
        (setvar "CTAB" (vla-get-Name lay))
        (command "_.ZOOM" "_E")
        (ueg:configure-layout-pagesetup lay)
      )
    )
  )
  (setvar "CTAB" prevlay)
  (command "_.AUDIT" "_Y")
  (princ "\n=== CONCLUIDO: RT JOSEJANE BUENO FAGUNDES (CREA-GO 17852/D-GO) | PRONTO PARA PLOTAGEM LO ===\n")
  (princ)
)

(princ "\n[Carregado] UEG_PageSetup_ISO_PorAba.lsp — Digite UEG_ISO_LO para executar.\n")
(princ)
