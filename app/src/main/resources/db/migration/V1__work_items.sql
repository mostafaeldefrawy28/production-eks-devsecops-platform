CREATE TABLE platform.work_item (
    id UUID PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX work_item_created_at_idx ON platform.work_item (created_at DESC, id);
