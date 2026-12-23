import { describe, expect, it } from 'vitest';
import { formatSalary, scoreTone } from '@/utils/cn';

describe('CareerIQ frontend utilities', () => {
  it('formats disclosed and undisclosed salary ranges clearly', () => {
    expect(formatSalary(null, null)).toBe('Not disclosed');
    expect(formatSalary(80000, 120000, 'USD')).toBe('$80,000 – $120,000');
  });

  it('maps transparent score thresholds consistently', () => {
    expect(scoreTone(86).label).toBe('Strong');
    expect(scoreTone(65).label).toBe('Good');
    expect(scoreTone(45).label).toBe('Developing');
    expect(scoreTone(20).label).toBe('Needs Work');
  });
});
