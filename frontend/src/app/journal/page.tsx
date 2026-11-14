import { getJournals } from '@/lib/actions';
import { JournalList } from '../components/journal/JournalList';
import type { Journal } from '@/lib/schema';

export default async function JournalsPage() {
    const rawJournals = await getJournals();
    // Transform DB query output to match JournalList's expected Journal interface
    const journals: (Journal & { thoughtCount?: number })[] = rawJournals.map(j => ({
        id: j.id,
        userId: '00000000-0000-0000-0000-000000000001',
        title: j.title,
        description: j.description,
        icon: j.icon,
        color: j.color,
        slug: null,
        deletedAt: null,
        isArchived: false,
        createdAt: new Date(),
        updatedAt: new Date(),
        thoughtCount: j.thoughtCount
    }));

    return <JournalList journals={journals} />;
}
