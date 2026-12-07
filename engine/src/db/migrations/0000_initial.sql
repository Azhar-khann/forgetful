CREATE EXTENSION IF NOT EXISTS vector;--> statement-breakpoint
CREATE TYPE "public"."note_event" AS ENUM('created', 'reinforced', 'faded', 'merged', 'superseded', 'removed', 'retrieved');--> statement-breakpoint
CREATE TYPE "public"."note_intent" AS ENUM('add', 'update', 'remove');--> statement-breakpoint
CREATE TYPE "public"."note_kind" AS ENUM('user_fact', 'preference', 'event', 'assistant_info', 'other');--> statement-breakpoint
CREATE TYPE "public"."note_status" AS ENUM('active', 'faded', 'merged', 'superseded', 'removed');--> statement-breakpoint
CREATE TABLE "extractions" (
	"session_hash" text NOT NULL,
	"extractor_version" text NOT NULL,
	"facts" jsonb NOT NULL,
	"input_tokens" integer NOT NULL,
	"output_tokens" integer NOT NULL,
	CONSTRAINT "extractions_session_hash_extractor_version_pk" PRIMARY KEY("session_hash","extractor_version")
);
--> statement-breakpoint
CREATE TABLE "mem_users" (
	"id" text PRIMARY KEY NOT NULL,
	"config" jsonb NOT NULL,
	"sim_time" timestamp
);
--> statement-breakpoint
CREATE TABLE "note_events" (
	"id" integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY (sequence name "note_events_id_seq" INCREMENT BY 1 MINVALUE 1 MAXVALUE 2147483647 START WITH 1 CACHE 1),
	"note_id" integer NOT NULL,
	"sim_time" timestamp NOT NULL,
	"event" "note_event" NOT NULL,
	"details" jsonb DEFAULT '{}'::jsonb NOT NULL
);
--> statement-breakpoint
CREATE TABLE "notes" (
	"id" integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY (sequence name "notes_id_seq" INCREMENT BY 1 MINVALUE 1 MAXVALUE 2147483647 START WITH 1 CACHE 1),
	"user_id" text NOT NULL,
	"text" text NOT NULL,
	"kind" "note_kind" NOT NULL,
	"intent" "note_intent" NOT NULL,
	"embedding" vector(1536) NOT NULL,
	"strength" double precision DEFAULT 1 NOT NULL,
	"created_at" timestamp NOT NULL,
	"last_touched_at" timestamp NOT NULL,
	"status" "note_status" DEFAULT 'active' NOT NULL,
	"merged_into" integer,
	"superseded_by" integer,
	"source_sessions" text[] NOT NULL
);
--> statement-breakpoint
CREATE TABLE "sessions" (
	"id" integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY (sequence name "sessions_id_seq" INCREMENT BY 1 MINVALUE 1 MAXVALUE 2147483647 START WITH 1 CACHE 1),
	"user_id" text NOT NULL,
	"session_label" text NOT NULL,
	"timestamp" timestamp NOT NULL,
	"turns" jsonb NOT NULL,
	CONSTRAINT "sessions_user_id_session_label_unique" UNIQUE("user_id","session_label")
);
--> statement-breakpoint
CREATE TABLE "usage" (
	"id" integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY (sequence name "usage_id_seq" INCREMENT BY 1 MINVALUE 1 MAXVALUE 2147483647 START WITH 1 CACHE 1),
	"user_id" text,
	"phase" text NOT NULL,
	"model" text NOT NULL,
	"input_tokens" integer NOT NULL,
	"output_tokens" integer NOT NULL,
	"reasoning_tokens" integer NOT NULL,
	"cost_usd" numeric(14, 10) NOT NULL,
	"duration_ms" integer NOT NULL,
	"called_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
ALTER TABLE "note_events" ADD CONSTRAINT "note_events_note_id_notes_id_fk" FOREIGN KEY ("note_id") REFERENCES "public"."notes"("id") ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
ALTER TABLE "notes" ADD CONSTRAINT "notes_user_id_mem_users_id_fk" FOREIGN KEY ("user_id") REFERENCES "public"."mem_users"("id") ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
ALTER TABLE "sessions" ADD CONSTRAINT "sessions_user_id_mem_users_id_fk" FOREIGN KEY ("user_id") REFERENCES "public"."mem_users"("id") ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
CREATE INDEX "note_events_note_id_idx" ON "note_events" USING btree ("note_id");--> statement-breakpoint
CREATE INDEX "notes_user_id_status_idx" ON "notes" USING btree ("user_id","status");