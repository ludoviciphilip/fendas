/**
 * Registro único de onde se conquista cada habilidade que se aprende. Lojas, baús, missões, Diário, ficha, wiki e testes
 * leem daqui. Só importa memory.ts: nada de jogo, para nunca entrar em ciclo.
 * Contrato: docs/MISSOES.md. Teste: scriptevent fendas:simfontes
 */
import { SKILLS } from "./memory";

/** a chave única: desligada, lojas, aulas e baús seguem a regra antiga. Só os testes a mudam em execução */
export const CONQUISTA = { ligada: true };

export type Destino = "mercador" | "academia" | "abadia" | "casa_torta" | "casa_toco" | "palafita" | "coven" | "vila_shadar" | "vila_feerico" | "vila_ventano" | "guarda" | "acampamento" | "forte" | "castelo" | "masmorra" | "chefe_guardiao_gelo" | "chefe_devorador_selva" | "chefe_verme_dunas" | "chefe_cleriga_corrompida" | "chefe_rei_sitiado" | "chefe_capitao_bandido" | "chefe_zefira" | "chefe_tres_irmas" | "chefe_experimento" | "chefe_reitor" | "prova_final" | "ala_ruinas" | "observatorio" | "torre" | "alquimista" | "circulo_druida";
/** o lugar planejado, quando o de hoje é provisório */
export type DestinoFinal = Destino | "experimento";
export type MoldeId = "travessia" | "seguir" | "imitar" | "achar" | "guardar" | "mudar" | "duelo" | "ritmo" | "colher" | "decifrar" | "resistir" | "preco" | "nenhum";
export type Tema = "cripta_neve" | "templo_selva" | "cripta_afundada" | "mina_deserto";

export interface Fonte {
  destino: Destino;
  molde: MoldeId;
  tarefa: string;
  pista: string;
  /** pode sair em sorteio de baú ou chefe (pergaminho ou Cinza) */
  sorteio: boolean;
  /** em Penas, só nas que o Mercador vende (Cinza tem o acréscimo da loja por cima) */
  preco?: number;
  /** tema da masmorra; sem tema, qualquer uma serve */
  tema?: Tema;
  /** fora da wiki, das mensagens e das listas */
  surpresa?: true;
  provisorio?: true;
  destinoFinal?: DestinoFinal;
}

export const LUGARES: Record<DestinoFinal, { nome: string; pista: string }> = {
  mercador: { nome: "Mercador da Fenda", pista: "" },
  academia: { nome: "Academia", pista: "Um aluno anotou na margem: \"o Mestre ensina quem faz, não quem paga\"." },
  abadia: { nome: "Abadia do Sino Baixo", pista: "O sino toca baixo onde a água subiu. Quem vigia lá ainda ensina." },
  casa_torta: { nome: "Casa Torta (Zulmira)", pista: "Dizem que há um corvo que avisa a dona antes de você bater." },
  casa_toco: { nome: "Casa do Toco (Vó Candeia)", pista: "Uma vela acesa dentro de um toco. A velha não aceita penas." },
  palafita: { nome: "Palafita (Taboa)", pista: "Lanternas sobre o brejo: se a água devolve a luz, há alguém lá." },
  coven: { nome: "Coven", pista: "Três pedras e um fogo verde. Vá de noite." },
  vila_shadar: { nome: "Vila Shadar-kai (Mestre)", pista: "Os de pele cinza guardam truques que só mostram a quem os ajuda." },
  vila_feerico: { nome: "Vila Feérica (Mestre)", pista: "Na clareira ainda cantam para quem não dorme." },
  vila_ventano: { nome: "Vila Ventana (Mestre)", pista: "No alto da serra, o vento imita gente." },
  guarda: { nome: "Guarda de qualquer vila", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver." },
  acampamento: { nome: "Acampamento de bandidos", pista: "Bandido guarda o que tomou de quem sabia lutar." },
  forte: { nome: "Forte de bandidos", pista: "O forte coleciona lâminas com nome." },
  castelo: { nome: "Castelo em Ruínas", pista: "A guarda do rei deixou os manuais para trás." },
  masmorra: { nome: "Fundo de masmorra", pista: "O que foi enterrado junto não era ouro." },
  chefe_guardiao_gelo: { nome: "Chefe: Guardião de Gelo", pista: "Sob a neve, um guarda que não derreteu." },
  chefe_devorador_selva: { nome: "Chefe: Devorador da Selva", pista: "O templo da selva mastiga." },
  chefe_verme_dunas: { nome: "Chefe: Verme das Dunas", pista: "A mina responde três batidas." },
  chefe_cleriga_corrompida: { nome: "Chefe: Clériga Corrompida", pista: "A cripta afundada ainda reza." },
  chefe_rei_sitiado: { nome: "Chefe: Rei Sitiado", pista: "Ninguém que ficou no castelo olhava para fora." },
  chefe_capitao_bandido: { nome: "Chefe: Capitão Bandido", pista: "O capitão nunca empresta nada." },
  chefe_zefira: { nome: "Chefe: Zéfira", pista: "Quem doma a tempestade ouve o que ela sabia." },
  prova_final: { nome: "Prova final da Academia", pista: "O Mestre só chama para o observatório quem já tem repertório." },
  ala_ruinas: { nome: "Ala em ruínas da Academia", pista: "Há uma ala que os alunos fingem não existir." },
  observatorio: { nome: "Observatório da Academia", pista: "O relógio do observatório anda para trás uma hora por noite." },
  torre: { nome: "Torre do Mago", pista: "A luz da torre apagou, os livros não." },
  chefe_tres_irmas: { nome: "Chefe: Três Irmãs", pista: "As pedras são três. Alguém ainda falta." },
  alquimista: { nome: "Casa alquímica (Silvério)", pista: "Fumaça colorida numa chaminé: tem gente misturando o que não devia." },
  circulo_druida: { nome: "Círculo druida (Aroeira)", pista: "Há uma árvore que vive as quatro estações ao mesmo tempo." },
  chefe_reitor: { nome: "Chefe: Reitor", pista: "O relógio do observatório anda para trás uma hora por noite." },
  experimento: { nome: "Experimento", pista: "Um frasco quebrado que muda de cor. O resto do tanque não está aqui." },
  chefe_experimento: { nome: "Chefe: Experimento", pista: "Um frasco quebrado que muda de cor. O resto do tanque não está aqui." },
};

export const FONTE: Record<string, Fonte> = {
  sombra_desobediente: { destino: "vila_shadar", molde: "imitar", tarefa: "Convencer a própria sombra, que se recusa a imitar você.", pista: "Um Mestre Shadar-kai discute em voz baixa com o chão.", sorteio: false },
  sementes_travessas: { destino: "circulo_druida", molde: "colher", tarefa: "Juntar de volta as sementes que fugiram do canteiro da Aroeira.", pista: "No círculo druida, o canteiro amanheceu vazio e cheio de pegadinhas.", sorteio: true },
  livro_faminto: { destino: "academia", molde: "colher", tarefa: "Alimentar o grimório que fugiu da estante, do jeito que ele quiser, ou passar a perna nele.", pista: "Há uma estante mordida na biblioteca.", sorteio: true },
  brado: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  orbe: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 19 },
  luz: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  saraivada: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 19 },
  passo_sombrio: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 17 },
  bosque: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  palma: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  maldicao: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  fogo_fatuo: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  sarca: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  lanca_raios: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 17 },
  sapo_brejo: { destino: "palafita", molde: "guardar", tarefa: "Vigiar a cozinha da Taboa enquanto o sapo dela tenta engolir tudo, a começar pela colher.", pista: "A colher grande da Taboa sumiu, e o brejo arrotou.", sorteio: true },
  nuvem_estimacao: { destino: "academia", molde: "seguir", tarefa: "Seguir uma nuvem fujona pelos corredores até ela aceitar companhia.", pista: "Choveu dentro da biblioteca, e só em cima de um aluno.", sorteio: true },
  constelacao: { destino: "observatorio", molde: "decifrar", tarefa: "Ligar as estrelas soltas do observatório na ordem certa.", pista: "Tem estrela fora do lugar no teto do observatório.", sorteio: false },
  giro_lamina: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  investida: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  pisotao: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  chuva_flechas: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_neve" },
  lanca_gelo: { destino: "academia", molde: "duelo", tarefa: "Derrubar alvos móveis que o eco solta.", pista: "O Mestre treina sozinho ao entardecer.", sorteio: true },
  teleporte: { destino: "academia", molde: "seguir", tarefa: "Seguir o aprendiz que some e reaparece.", pista: "Um aluno atrasado nunca usa a porta.", sorteio: true, surpresa: true },
  meteoro: { destino: "prova_final", molde: "duelo", tarefa: "Prova final, três levas de ecos.", pista: "O céu do observatório tem um buraco.", sorteio: false },
  julgamento: { destino: "abadia", molde: "duelo", tarefa: "Julgar o eco certo entre os que se escondem.", pista: "O claustro tem visitantes que não pisam.", sorteio: false },
  escudo_fe: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  dreno: { destino: "casa_toco", molde: "preco", tarefa: "Reacender a vela dando e tomando de volta.", pista: "A vela da Vó pede o que você tem.", sorteio: true },
  tempestade: { destino: "ala_ruinas", molde: "nenhum", tarefa: "Abrir o baú do fundo da ala.", pista: "Alguém trancou o mau tempo num baú.", sorteio: false, surpresa: true },
  explosao_arcana: { destino: "academia", molde: "guardar", tarefa: "Proteger o cristal instável e estourar os ecos em grupo.", pista: "O cristal do observatório zumbe.", sorteio: false },
  fio_execucao: { destino: "chefe_rei_sitiado", molde: "nenhum", tarefa: "Vencer o Rei Sitiado pela primeira vez.", pista: "Ninguém que ficou no castelo olhava para fora.", sorteio: false, surpresa: true },
  fenda_terrestre: { destino: "chefe_verme_dunas", molde: "nenhum", tarefa: "Vencer o Verme das Dunas pela primeira vez.", pista: "A mina responde três batidas.", sorteio: false, surpresa: true },
  lamina_vendaval: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  investida_perfurante: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  lanca_gancho: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  passo_fantasma: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta Afundada.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_afundada" },
  grito_guerra: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 19 },
  contra_golpe: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  machado_giratorio: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  furia_lenhador: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  danca_sombras: { destino: "chefe_cleriga_corrompida", molde: "nenhum", tarefa: "Vencer a Clériga Corrompida pela primeira vez.", pista: "A cripta afundada ainda reza.", sorteio: false, surpresa: true },
  marca_carrasco: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  lua_cheia: { destino: "chefe_rei_sitiado", molde: "nenhum", tarefa: "Vencer o Rei Sitiado pela primeira vez.", pista: "Ninguém que ficou no castelo olhava para fora.", sorteio: false, surpresa: true },
  salto_dragao: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Mina do Deserto.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "mina_deserto" },
  corte_lunar: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_neve" },
  sino_quebrado: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_neve" },
  mil_estocadas: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Templo da Selva.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "templo_selva" },
  mare_alta: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta Afundada.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_afundada" },
  jardim_laminas: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  valsa_aco: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  racha_couraca: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  ciclone_rubro: { destino: "chefe_devorador_selva", molde: "nenhum", tarefa: "Vencer o Devorador da Selva pela primeira vez.", pista: "O templo da selva mastiga.", sorteio: false, surpresa: true },
  colheita_vermelha: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Templo da Selva.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "templo_selva" },
  leque_punhais: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  veu_fumaca: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 27 },
  veneno_antigo: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta Afundada.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_afundada" },
  moinho_aco: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  lua_minguante: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_neve" },
  hora_marcada: { destino: "chefe_verme_dunas", molde: "nenhum", tarefa: "Vencer o Verme das Dunas pela primeira vez.", pista: "A mina responde três batidas.", sorteio: false, surpresa: true },
  espantalho: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  sulco: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  ultima_safra: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Templo da Selva.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "templo_selva" },
  estandarte: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  foice_lancada: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  ceifa_reunida: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  martelo_juizo: { destino: "abadia", molde: "imitar", tarefa: "Copiar o golpe do Mestre da Abadia.", pista: "O sino toca baixo onde a água subiu. Quem vigia lá ainda ensina.", sorteio: true },
  pele_ferro: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  abalo: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  lanca_relampago: { destino: "chefe_guardiao_gelo", molde: "nenhum", tarefa: "Vencer o Guardião de Gelo pela primeira vez.", pista: "Sob a neve, um guarda que não derreteu.", sorteio: false, surpresa: true },
  voo_andorinha: { destino: "chefe_zefira", molde: "nenhum", tarefa: "Vencer Zéfira pela primeira vez.", pista: "Quem doma a tempestade ouve o que ela sabia.", sorteio: false, surpresa: true },
  olho_mar: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta Afundada.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_afundada" },
  arpao: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  chamado_tormenta: { destino: "chefe_zefira", molde: "nenhum", tarefa: "Vencer Zéfira pela primeira vez.", pista: "Quem doma a tempestade ouve o que ela sabia.", sorteio: false, surpresa: true },
  abraco_mare: { destino: "palafita", molde: "travessia", tarefa: "Resgatar a lanterna no fundo sem afundar.", pista: "Lanternas sobre o brejo: se a água devolve a luz, há alguém lá.", sorteio: true },
  tiro_certeiro: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  bala_explosiva: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  mao_ligeira: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  coronhada: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  chuva_chumbo: { destino: "chefe_capitao_bandido", molde: "nenhum", tarefa: "Vencer o Capitão Bandido pela primeira vez.", pista: "O capitão nunca empresta nada.", sorteio: false, surpresa: true },
  muralha: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  rebatida: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  enterro: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "cripta_neve" },
  teimosia: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  horizonte: { destino: "chefe_rei_sitiado", molde: "nenhum", tarefa: "Vencer o Rei Sitiado pela primeira vez.", pista: "Ninguém que ficou no castelo olhava para fora.", sorteio: false, surpresa: true },
  quebra_guarda: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  vaivem: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  duelo: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  tesoura: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  ultima_legua: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  arremesso_volta: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  lenha_seca: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  rasteira: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  ricochete: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  cravada: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Templo da Selva.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "templo_selva" },
  rajada: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  gancho_ceu: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  tremor: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  agarrao: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Mina do Deserto.", pista: "O que foi enterrado junto não era ouro.", sorteio: true, tema: "mina_deserto" },
  ossos_ferro: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  ariete: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  saque_relampago: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  flores_aco: { destino: "academia", molde: "imitar", tarefa: "Copiar o golpe do espadachim-aluno.", pista: "Um aluno anotou na margem: \"o Mestre ensina quem faz, não quem paga\".", sorteio: true },
  agua_corrente: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  pacto_rubro: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  ultimo_clique: { destino: "chefe_capitao_bandido", molde: "nenhum", tarefa: "Vencer o Capitão Bandido pela primeira vez.", pista: "O capitão nunca empresta nada.", sorteio: false, surpresa: true },
  corta_flechas: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  flecha_estelar: { destino: "chefe_zefira", molde: "nenhum", tarefa: "Vencer Zéfira pela primeira vez.", pista: "Quem doma a tempestade ouve o que ela sabia.", sorteio: false, surpresa: true },
  leque_flechas: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  flecha_ancora: { destino: "forte", molde: "nenhum", tarefa: "Abrir o primeiro baú de um forte de bandidos.", pista: "O forte coleciona lâminas com nome.", sorteio: true },
  salto_falcao: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  olho_falcao: { destino: "guarda", molde: "imitar", tarefa: "Copiar o golpe de um guarda de vila.", pista: "Todo guarda de vila aprendeu um golpe antes de ganhar o posto. Peça para ver.", sorteio: true },
  cao_caca: { destino: "castelo", molde: "nenhum", tarefa: "Abrir o primeiro baú do Castelo em Ruínas.", pista: "A guarda do rei deixou os manuais para trás.", sorteio: true },
  flecha_partida: { destino: "chefe_cleriga_corrompida", molde: "nenhum", tarefa: "Vencer a Clériga Corrompida pela primeira vez.", pista: "A cripta afundada ainda reza.", sorteio: false, surpresa: true },
  flecha_perfurante: { destino: "acampamento", molde: "nenhum", tarefa: "Abrir o primeiro baú de um acampamento de bandidos; o que vem combina com a arma na mão.", pista: "Bandido guarda o que tomou de quem sabia lutar.", sorteio: true },
  prisao_gelo: { destino: "chefe_guardiao_gelo", molde: "nenhum", tarefa: "Vencer o Guardião de Gelo pela primeira vez.", pista: "Sob a neve, um guarda que não derreteu.", sorteio: false, surpresa: true },
  brasa: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 17 },
  jato_dagua: { destino: "academia", molde: "mudar", tarefa: "Apagar o incêndio da estufa e girar a roda.", pista: "A estufa cheira a fumaça.", sorteio: true },
  labareda: { destino: "academia", molde: "mudar", tarefa: "Acender os braseiros do salão com um só sopro cada.", pista: "Há braseiros que ninguém acende há anos.", sorteio: true },
  trilha_gelo: { destino: "academia", molde: "travessia", tarefa: "Atravessar o lago congelando o caminho.", pista: "O lago perto da escola guarda um livro na outra margem.", sorteio: true },
  bolha: { destino: "alquimista", molde: "guardar", tarefa: "Levar uma galinha com o ovo pelo terreiro do Silvério, debaixo da bolha.", pista: "Um homem de casaco verde precisa levar um ovo sem que nada pingue nele.", sorteio: true },
  raio_saltador: { destino: "academia", molde: "decifrar", tarefa: "Achar a ordem dos para-raios pelo som.", pista: "Depois da chuva o telhado canta.", sorteio: false },
  rajada_fogo: { destino: "chefe_experimento", molde: "nenhum", tarefa: "Vencer o Experimento pela primeira vez.", pista: "Um frasco quebrado que muda de cor. O resto do tanque não está aqui.", sorteio: false, surpresa: true },
  jato_glacial: { destino: "chefe_experimento", molde: "nenhum", tarefa: "Vencer o Experimento pela primeira vez.", pista: "Um frasco quebrado que muda de cor. O resto do tanque não está aqui.", sorteio: false, surpresa: true },
  corrente_raios: { destino: "chefe_experimento", molde: "nenhum", tarefa: "Vencer o Experimento pela primeira vez.", pista: "Um frasco quebrado que muda de cor. O resto do tanque não está aqui.", sorteio: false, surpresa: true },
  mare: { destino: "circulo_druida", molde: "mudar", tarefa: "Levar a água do verão ao canteiro do inverno, no círculo druida.", pista: "Uma das estações está seca.", sorteio: true },
  lanca_solar: { destino: "abadia", molde: "mudar", tarefa: "Abrir as janelas na ordem do sol.", pista: "Ao meio-dia um raio toca o chão.", sorteio: false },
  espelho_luz: { destino: "abadia", molde: "mudar", tarefa: "Levar a luz da rosácea ao fundo da cripta com reflexos.", pista: "A rosácea ilumina o lugar errado.", sorteio: true },
  farol: { destino: "casa_toco", molde: "seguir", tarefa: "Seguir o fogo-fátuo que foge, levando a própria luz.", pista: "Depois do escuro, uma luzinha foge do toco.", sorteio: true },
  garra_sombra: { destino: "vila_shadar", molde: "imitar", tarefa: "Copiar o gesto do Mestre das sombras.", pista: "O Mestre nunca usa as mãos que você vê.", sorteio: true },
  manto_sombra: { destino: "vila_shadar", molde: "travessia", tarefa: "Passar pelas lanternas da vila sem acender nenhuma.", pista: "Há um caminho onde as lanternas falham.", sorteio: true },
  poco_sombra: { destino: "coven", molde: "resistir", tarefa: "Ficar no centro do círculo enquanto puxam.", pista: "O fogo verde não projeta sombra para fora.", sorteio: false },
  bencao_forca: { destino: "abadia", molde: "guardar", tarefa: "Sustentar o sineiro enquanto ele puxa o sino.", pista: "O sineiro está fraco.", sorteio: true },
  bencao_amparo: { destino: "abadia", molde: "guardar", tarefa: "Amparar o peregrino na ponte alagada.", pista: "Um peregrino ficou do lado errado da água.", sorteio: true },
  bencao_vigilia: { destino: "chefe_cleriga_corrompida", molde: "nenhum", tarefa: "Vencer a Clériga Corrompida pela primeira vez.", pista: "A cripta afundada ainda reza.", sorteio: false, surpresa: true },
  maldicao_peso: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 17 },
  maldicao_silencio: { destino: "palafita", molde: "seguir", tarefa: "Calar o que grita no mangue, achando-o pelo som.", pista: "Alguém imita a voz da Taboa.", sorteio: true },
  maldicao_elo: { destino: "coven", molde: "duelo", tarefa: "Amarrar dois ecos e ferir um pelo outro.", pista: "As duas pedras menores estão ligadas.", sorteio: true },
  barreira_arcana: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 23 },
  juramento_luz: { destino: "abadia", molde: "resistir", tarefa: "Manter o juramento de pé sob os golpes.", pista: "Há um nome gravado embaixo do altar.", sorteio: true },
  coluna_aurora: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta de Neve.", pista: "No gelo há uma manhã presa.", sorteio: true, tema: "cripta_neve" },
  sudario_sombra: { destino: "coven", molde: "travessia", tarefa: "Cruzar a clareira sem ser visto pelas pedras.", pista: "As pedras olham.", sorteio: true },
  hino_guerra: { destino: "abadia", molde: "achar", tarefa: "Achar as três folhas do hino na capela afundada.", pista: "Falta uma estrofe no púlpito.", sorteio: false },
  sentenca: { destino: "chefe_tres_irmas", molde: "nenhum", tarefa: "Vencer as Três Irmãs pela primeira vez.", pista: "As pedras são três. Alguém ainda falta.", sorteio: false, surpresa: true },
  lamento: { destino: "coven", molde: "ritmo", tarefa: "Responder ao lamento no tempo dele.", pista: "De madrugada alguém chora em três vozes.", sorteio: true, surpresa: true },
  ultimo_canto: { destino: "chefe_rei_sitiado", molde: "nenhum", tarefa: "Vencer o Rei Sitiado pela primeira vez.", pista: "Ninguém que ficou no castelo olhava para fora.", sorteio: false, surpresa: true },
  muralha_chamas: { destino: "academia", molde: "guardar", tarefa: "Segurar a porta da biblioteca contra ecos.", pista: "A porta da biblioteca tem marcas de fogo do lado de fora.", sorteio: false },
  chuva_mansa: { destino: "alquimista", molde: "mudar", tarefa: "Na estufa do alquimista, apagar os fogareiros e regar os vasos secos.", pista: "Uma cúpula de vidro cheira a queimado.", sorteio: false },
  fogo_juizo: { destino: "chefe_verme_dunas", molde: "nenhum", tarefa: "Vencer o Verme das Dunas pela primeira vez.", pista: "A mina responde três batidas.", sorteio: false, surpresa: true },
  marca_destino: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Templo da Selva.", pista: "O mural do templo marca um só.", sorteio: true, tema: "templo_selva" },
  punho_fe: { destino: "abadia", molde: "imitar", tarefa: "Repetir as três posições do Mestre.", pista: "O Mestre reza de punhos fechados.", sorteio: true },
  combo_cem_maos: { destino: "abadia", molde: "imitar", tarefa: "Copiar o golpe do Mestre da Abadia.", pista: "O sino toca baixo onde a água subiu. Quem vigia lá ainda ensina.", sorteio: true },
  tempo_lento: { destino: "chefe_reitor", molde: "nenhum", tarefa: "Vencer o Reitor.", pista: "O pêndulo atrasa quando você olha.", sorteio: false, surpresa: true },
  retroceder: { destino: "chefe_reitor", molde: "nenhum", tarefa: "Vencer o Reitor.", pista: "Há um vaso que se quebra toda noite.", sorteio: false, surpresa: true },
  apressar: { destino: "chefe_reitor", molde: "nenhum", tarefa: "Vencer o Reitor.", pista: "As portas do corredor têm pressa.", sorteio: false, surpresa: true },
  raizes_vivas: { destino: "circulo_druida", molde: "guardar", tarefa: "Proteger a muda na clareira do círculo, prendendo quem a ataca.", pista: "A muda nova não tem casca.", sorteio: true },
  dom_vida: { destino: "circulo_druida", molde: "guardar", tarefa: "Curar o bicho ferido na clareira e levá-lo ao círculo.", pista: "Alguma coisa chora perto da raiz.", sorteio: true, surpresa: true },
  florescer: { destino: "chefe_devorador_selva", molde: "nenhum", tarefa: "Vencer o Devorador da Selva pela primeira vez.", pista: "O templo da selva mastiga.", sorteio: false, surpresa: true },
  miragens: { destino: "vila_ventano", molde: "decifrar", tarefa: "Achar o verdadeiro Mestre entre as cópias.", pista: "No alto da serra há três mestres.", sorteio: true, surpresa: true },
  veu_esquecido: { destino: "torre", molde: "nenhum", tarefa: "Abrir o primeiro baú de uma Torre do Mago.", pista: "A última página pede para ser esquecida.", sorteio: true },
  pavor: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: Cripta Afundada.", pista: "Ninguém desce o último degrau.", sorteio: true, tema: "cripta_afundada" },
  flutuar: { destino: "academia", molde: "travessia", tarefa: "Subir a torre sem escada.", pista: "O último andar não tem escada, e tem luz.", sorteio: true },
  ponte_mana: { destino: "academia", molde: "travessia", tarefa: "Cruzar o vão da ala em ruínas.", pista: "Do outro lado do vão há uma estante inteira.", sorteio: true },
  mao_mana: { destino: "academia", molde: "mudar", tarefa: "Levar três pesos aos pratos certos sem tocar neles.", pista: "O bibliotecário não alcança a prateleira de cima.", sorteio: true },
  voar: { destino: "chefe_zefira", molde: "nenhum", tarefa: "Vencer Zéfira pela primeira vez.", pista: "Quem doma a tempestade ouve o que ela sabia.", sorteio: false, surpresa: true },
  trocar_material: { destino: "alquimista", molde: "colher", tarefa: "Reconhecer três amostras e levá-las ao caldeirão do alquimista.", pista: "O alquimista precisa de pedra que nunca viu sol.", sorteio: true },
  pele_pedra: { destino: "alquimista", molde: "resistir", tarefa: "Tomar o preparado do Silvério e aguentar os golpes do espantalho.", pista: "\"Vai doer menos do que parece.\"", sorteio: true },
  arma_mudada: { destino: "alquimista", molde: "colher", tarefa: "Temperar o metal no fogo, no frio e na trovoada, junto do caldeirão do alquimista.", pista: "O metal lembra da forma que teve.", sorteio: true },
  fio_destino: { destino: "casa_torta", molde: "seguir", tarefa: "Seguir o corvo até o que ele escondeu.", pista: "O corvo de Zulmira pegou o que não devia.", sorteio: true },
  olho_distante: { destino: "casa_torta", molde: "decifrar", tarefa: "Dizer o que há nos três ninhos sem subir.", pista: "Ela quer saber sem sair da cadeira.", sorteio: true },
  ler_inimigo: { destino: "casa_torta", molde: "decifrar", tarefa: "Apontar qual visitante mente.", pista: "Três bateram à porta. Só um tem sombra certa.", sorteio: true, surpresa: true },
  osso_guardiao: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 19 },
  erguer_ossos: { destino: "masmorra", molde: "nenhum", tarefa: "Abrir o baú do salão depois do chefe: qualquer cripta.", pista: "Os ossos da cripta apontam para o baú.", sorteio: false },
  ultimo_suspiro: { destino: "casa_toco", molde: "guardar", tarefa: "Velar um morto que não quer ir, até o galo.", pista: "A Vó não vela sozinha.", sorteio: true, surpresa: true },
  veu_aprendiz: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 8 },
  estrondo: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  marcha_trovao: { destino: "mercador", molde: "nenhum", tarefa: "Comprar do Mercador da Fenda, no Santuário.", pista: "", sorteio: true, preco: 15 },
  canto_abrigo: { destino: "abadia", molde: "ritmo", tarefa: "Cantar com o sino até a água baixar um degrau.", pista: "O sino marca um compasso.", sorteio: true },
  coro_hipnotico: { destino: "palafita", molde: "ritmo", tarefa: "Reger os sapos do brejo no compasso.", pista: "À noite o brejo canta fora do tom.", sorteio: true, surpresa: true },
  acalanto: { destino: "vila_feerico", molde: "ritmo", tarefa: "Adormecer o bicho que ronda a clareira.", pista: "Alguém não dorme há muitas luas.", sorteio: true },
  grande_final: { destino: "chefe_zefira", molde: "nenhum", tarefa: "Vencer Zéfira pela primeira vez.", pista: "Quem doma a tempestade ouve o que ela sabia.", sorteio: false, surpresa: true },
};

const ids = () => Object.keys(FONTE);
/** povo de quem ensina, nos lugares que são de um povo só; o guarda é do povo da vila dele */
export const POVO_QUE_ENSINA: Partial<Record<Destino, string>> = { vila_shadar: "shadar", vila_feerico: "feerico", vila_ventano: "ventano" };
/**
 * Reputação (0 a 100) que a aula pede com o povo de quem ensina: 20 = Conhecido, 40 = Amigo. Guarda mostra o golpe a quem já é
 * conhecido, e os golpes mais exigentes só a amigos; o Mestre de vila só ensina amigos. Quem não é de povo nenhum não pede.
 */
export function reputacaoDaAula(id: string): number {
  const f = FONTE[id];
  if (!f) return 0;
  if (f.destino === "guarda") return Math.max(0, ...Object.values(SKILLS[id].req).map(Number)) >= 16 ? 40 : 20;
  return POVO_QUE_ENSINA[f.destino] ? 40 : 0;
}

export const porDestino = (d: Destino): string[] => ids().filter((id) => FONTE[id].destino === d);
export const porMolde = (m: MoldeId): string[] => ids().filter((id) => FONTE[id].molde === m);
/** o que pode sair ao acaso: "cinza" são as técnicas presas à arma, "pergaminho" o resto */
export const sorteaveis = (tipo?: "cinza" | "pergaminho"): string[] => ids().filter((id) => FONTE[id].sorteio && (!tipo || !!SKILLS[id].art === (tipo === "cinza")));
/** o que o Mercador vende quando a chave está ligada */
export const vendidas = (): string[] => porDestino("mercador");
