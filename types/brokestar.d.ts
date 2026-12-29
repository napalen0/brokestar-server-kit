/** Brokestar server resources: synchronous QuickJS globals, not Node workers. */
declare namespace Brokestar {
  type Value = null | boolean | number | string | Value[] | { [key: string]: Value };
  type Key = string | number;
  interface Position { x: number; y: number; z: number }
  interface Player extends Position {
    id: number;
    name: string;
    lang: string;
    account?: number;
    identifier?: string;
    character_revision?: number;
    character_look?: string;
    in_world: boolean;
    heading: number;
    dimension: number;
    money: number;
    vehicle: number;
    seat: number;
    health?: number;
    role: string;
    ping: number;
    model?: number;
  }
  /** Events can arrive before the first full player snapshot or after departure. */
  type Sender = Pick<Player, "id" | "name" | "lang"> & Partial<Player>;
  interface Events {
    resourceStart: [];
    resourceStop: [];
    playerJoin: [player: Sender];
    playerLeave: [player: Sender, reason: string];
    playerDeath: [victim: Sender, killer: Sender | null];
    playerRespawn: [player: Sender];
    chat: [player: Sender, text: string];
    console: [line: string];
    zoneEnter: [zoneId: number, playerId: number];
    zoneExit: [zoneId: number, playerId: number];
  }
  interface Vehicle extends Position {
    id: number;
    model: number;
    heading: number;
    dimension: number;
    owner: number;
    creator: number;
    resource?: string;
  }
  interface VehicleStatus {
    /** Assigned at creation; never treat as an access token or a persistent ID. */
    plate?: string;
    body: number;
    engine: number;
    engine_running: boolean;
    lights: number;
    health_controlled: boolean;
    fuel?: number;
    doors: number;
    door_mask: number;
    trunk: boolean;
    window_mask: number;
    windows_down: number;
    damage: number;
    dirt?: number;
    speed: number;
    trailer: number;
  }
  interface Blip extends Position {
    id: number;
    style: number;
    sprite: number;
    name: number;
    scale: number;
    radius: number;
    modifiers: number[] | Record<string, never>;
    dimension?: number;
    player?: number;
  }
  interface BlipFields extends Partial<Position> {
    style?: Key;
    sprite?: Key;
    name?: Key;
    scale?: number;
    radius?: number;
    modifiers?: Key[];
    dimension?: number | false;
    player?: number | false;
  }
  interface Stack { item: string; metadata: string; count: number; weight: number; stack: number }
  interface Capacity { weight: number; slots: number; max_weight: number; max_slots: number }
  type SqlValue = string | number | null;
  type Params = readonly (SqlValue | boolean)[];
  interface Statement { sql: string; params?: Params }
}

declare function log(...args: Brokestar.Value[]): void;
declare function hash(key: Brokestar.Key): number;
declare const commands: {
  add(name: string, handler: (player: Brokestar.Sender, args: string) => void): void;
};
declare const events: {
  on<K extends keyof Brokestar.Events>(name: K, handler: (...args: Brokestar.Events[K]) => void): void;
  on(name: string, handler: (...args: Brokestar.Value[]) => void): void;
  on_client(name: string, handler: (player: Brokestar.Sender, ...args: Brokestar.Value[]) => void): void;
  emit(name: string, ...args: Brokestar.Value[]): void;
  /** Use null for all players. */
  emit_client(to: number | null, name: string, ...args: Brokestar.Value[]): void;
};
declare const players: {
  get(id: number): Brokestar.Player | null;
  all(): Brokestar.Player[];
  allowed(id: number, object: string): boolean;
  tell(id: number, text: string): void;
  set_model(id: number, model: Brokestar.Key | null): void;
  set_dimension(id: number, dimension: number): void;
  teleport(id: number, x: number, y: number, z: number, heading?: number): void;
  set_appearance(id: number, model: number, outfit: string | number): void;
  get_appearance(id: number): { model: number; outfit: string | number } | null;
  appearance_limits(model: number): number[] | null;
  /** Integer, 0 to 100. */
  set_health(id: number, hp: number): void;
  heal(id: number, amount?: number): void;
  revive(id: number, hp?: number): void;
  freeze(id: number, on: boolean): void;
};
declare const chat: { broadcast(text: string): void };
declare const maps: {
  status(): { enabled: boolean; count: number } | null;
  enable(enabled: boolean): boolean;
};
interface ScenePed extends Brokestar.Position {
  id: number; model: string; heading: number; radius: number; dimension: number;
  frozen: boolean; visible: boolean; scenario: string;
}
type SceneBone = "skel_head" | "skel_spine2" | "skel_l_hand" | "skel_r_hand" | "skel_l_foot" | "skel_r_foot"
  | "skel_l_forearm" | "skel_r_forearm" | "skel_l_upperarm" | "skel_r_upperarm";
interface SceneMount {
  right?: number; forward?: number; up?: number;
  pitch?: number; roll?: number; yaw?: number;
}
type SceneEntry = ScenePed & ({ kind: "ped" } | {kind: "object"; parent?: number; bone?: SceneBone; mount?: Required<SceneMount>});
declare const entities: {
  create_ped(fields: Pick<ScenePed, "model" | "x" | "y" | "z"> & Partial<Omit<ScenePed, "id">>): number;
  set(id: number, patch: Partial<Omit<ScenePed, "model" | "id">>): boolean;
  create_object(fields: Pick<ScenePed, "model" | "x" | "y" | "z"> & Partial<Omit<ScenePed, "id" | "scenario">>): number;
  attach(object: number, ped: number, bone: SceneBone, options?: SceneMount): boolean;
  detach(object: number): boolean;
  get(id: number): SceneEntry | null;
  all(): SceneEntry[];
  delete(id: number): boolean;
};
declare const voice: {
  radio(id: number, channel: string): boolean;
  call(caller: number, target: number): boolean;
  answer(target: number, caller: number): boolean;
  leave(id: number): boolean;
  mute(listener: number, speaker: number, muted: boolean): boolean;
  status(id: number): { mode: "nearby" | "busy" } | { mode: "radio"; channel: string } |
    { mode: "dialing" | "ringing" | "call"; peer: number } | null;
};
declare const world: {
  set_time(hour: number, minute?: number): void;
  set_weather(name: string): void;
  set_rules(fields: Partial<Record<"combat" | "damage" | "pvp_damage" | "population" | "vehicle_loot", boolean>>): void;
};
declare const storage: {
  get(key: string): string | null;
  set(key: string, value: string): void;
  delete(key: string): boolean;
};
declare const inventory: {
  define(item: string, weight: number, stack: number): boolean;
  set_limits(owner: string, max_weight: number, max_slots: number): boolean;
  add(owner: string, item: string, quantity: number, metadata?: string): boolean;
  remove(owner: string, item: string, quantity: number, metadata?: string): boolean;
  transfer(from: string, to: string, item: string, quantity: number, metadata?: string): boolean;
  /** Omit metadata to count all variants, or use "" for only the default variant. */
  count(owner: string, item: string, metadata?: string): number;
  list(owner: string): Brokestar.Stack[];
  status(owner: string): Brokestar.Capacity;
  clear(owner: string): boolean;
};
declare const bags: {
  global(key: string): Brokestar.Value;
  player(id: number, key: string): Brokestar.Value;
  vehicle(id: number, key: string): Brokestar.Value;
  set_global(key: string, value: Brokestar.Value): void;
  set_player(id: number, key: string, value: Brokestar.Value): void;
  set_vehicle(id: number, key: string, value: Brokestar.Value): void;
};
declare const vehicles: {
  create(fields: Brokestar.Position & { model: Brokestar.Key; heading?: number; dimension?: number; plate_prefix?: string }): number;
  get(id: number): Brokestar.Vehicle | null;
  destroy(id: number): boolean;
  all(): Brokestar.Vehicle[];
  status(id: number): Brokestar.VehicleStatus | null;
  set_door(id: number, index: 0 | 1 | 2 | 3 | 4 | 5, open: boolean | null): boolean;
  set_trunk(id: number, open: boolean | null): boolean;
  set_window(id: number, index: 0 | 1 | 2 | 3, down: boolean): boolean;
  /** 0 off, 2 low, 10 high; add 16 left, 32 right, 48 hazards. null releases. */
  set_lights(id: number, mask: number | null): boolean;
  set_health(id: number, body: number, engine: number): boolean;
  release_health(id: number): boolean;
  set_fuel(id: number, percent: number | null): boolean;
};
declare const sql: {
  execute(statement: string, params?: Brokestar.Params): number;
  query(statement: string, params?: Brokestar.Params): Record<string, Brokestar.SqlValue>[];
  transaction(statements: readonly Brokestar.Statement[]): number;
};
declare const blips: {
  create(fields: Brokestar.BlipFields): number;
  remove(id: number): void;
  set(id: number, fields: Brokestar.BlipFields): void;
  get(id: number): Brokestar.Blip | null;
  all(): Brokestar.Blip[];
};
