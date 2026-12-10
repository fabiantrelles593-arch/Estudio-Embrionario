# Matriz de cobertura biológica

> Generada desde `geovida.coverage`. Una fila «Sin datos» es investigación futura, no un hueco a rellenar con resultados artificiales. Las especies no se convierten entre sí.

| Especie | Etapa | Estadios | Modalidad | Organismo completo | Estructuras | Referencia | Conjunto | Estado | Notas |
|---|---|---|---|---|---|---|---|---|---|
| *Homo sapiens* | Preimplantación (cigoto–blastocisto) | CS1–CS4 | — | No | — | — | — | Sin datos | Requiere microscopía de embriones; no hay conjunto con licencia compatible identificado |
| *Homo sapiens* | Implantación, gastrulación, neurulación | CS5–CS12 | — | No | — | — | — | Sin datos | Colecciones históricas (p. ej. Carnegie, Kyoto) sin acceso verificado |
| *Homo sapiens* | Organogénesis | CS13–CS23 | — | No | — | — | — | Sin datos | Atlas 3D publicados (fichas en docs/estado_del_arte) sin datos descargados con licencia verificada |
| *Homo sapiens* | Periodo fetal, cabeza | Los tres trimestres (sin edad por imagen) | Ecografía 2D | No | Contorno craneal en el plano de la circunferencia cefálica | Anotación de los autores (elipse) | `hc18` | Medido por el proyecto | H27 |
| *Homo sapiens* | Periodo fetal, cabeza, abdomen y fémur | 14–40 semanas | Ecografía 2D | No | Contorno craneal en el plano de la circunferencia cefálica, Sección abdominal en el plano de la circunferencia abdominal, Fémur | Anotación de los autores | `mcfb` | Medido por el proyecto | H28, H30; CC BY-NC-SA: sin redistribución |
| *Homo sapiens* | Periodo fetal, abdomen (barrido a ciegas) | No incluidos | Ecografía 2D | No | Sección abdominal en el plano de la circunferencia abdominal | Anotación de los autores | `acouslic` | Medido por el proyecto | H29, fuera de propósito |
| *Mus musculus* | Preimplantación a gastrulación | TS1–TS12 | — | No | — | — | — | Sin datos |  |
| *Mus musculus* | Organogénesis media | E10–E14.5 (días post coito) | Ecografía 3D de alta frecuencia | Sí (máscara de cuerpo) | Organismo completo, Ventrículos cerebrales | Segmentación manual publicada | `qiu2021` | Medido por el proyecto | H11–H25; 48 de 231 máscaras de cuerpo no pasan la comprobación de cabeceras (0 de ventrículos); su topología fina no sirve como verdad (docs/maskqc/RESULTADOS_QIU_MASCARAS.md) |
| *Mus musculus* | Organogénesis tardía | E15.5 y E18.5 | Micro-TC | Sí (imagen) | Cráneo | Landmarks de los autores | `musmorph_impc` | Medido por el proyecto | P3, ONTO-MAP, MORPHO-TRACE: landmarks craneales |
| *Mus musculus* | Organogénesis tardía, multiórgano | E15.5 (80 controles C57BL/6N) | Micro-TC con yodo | No (12 órganos y estructuras) | Pulmones, Riñones, Estómago, Hígado, Glándulas suprarrenales, Recto, Vejiga urinaria, Timo (esbozos), Ventrículos cerebrales, Médula espinal, Eje vertebral, Ventrículos cardíacos | Atlas KOMP2 propagado por registro | `musmorph_impc` | Medido por el proyecto | Solo descriptivo: volumen fiable en 10 de 12; topología heredada del atlas, nunca fiable; sin mutantes (docs/trace/RESULTADOS_PERFILES_MUSMORPH.md) |
| *Mus musculus* | Organogénesis tardía, multiórgano | E15.5 | Micro-TC (modelo de segmentación) | Sí | — | Modelo MEMOS | `memos_pesos` | Disponible, no medido | Pesos sin licencia declarada: solo uso local |
| *Danio rerio* | Todo el desarrollo | Periodos de Kimmel | — | No | — | — | — | Sin datos | No hay datos ni experimentos registrados en el proyecto |
