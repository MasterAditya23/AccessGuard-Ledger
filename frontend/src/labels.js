export const LABELS = {
  "user:1": "rahul",
  "user:2": "priya",
  "group:1": "Engineering",
  "group:2": "Dev Team",
  "group:3": "Finance Team",
  "resource:1": "Financial Records",
  "resource:2": "Dev Tools",
};

export function label(id) {
  return LABELS[id] ?? id;
}

