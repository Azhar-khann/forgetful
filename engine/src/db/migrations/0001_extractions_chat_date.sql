ALTER TABLE "extractions" DROP CONSTRAINT "extractions_session_hash_extractor_version_pk";--> statement-breakpoint
ALTER TABLE "extractions" ADD COLUMN "chat_date" date NOT NULL;--> statement-breakpoint
ALTER TABLE "extractions" ADD CONSTRAINT "extractions_session_hash_chat_date_extractor_version_pk" PRIMARY KEY("session_hash","chat_date","extractor_version");
