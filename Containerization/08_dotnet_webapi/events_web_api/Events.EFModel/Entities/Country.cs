using System;
using System.Collections.Generic;

namespace Events.EFModel.Entities;

public partial class Country
{
    public string Code { get; set; } = null!;

    public string Alpha3 { get; set; } = null!;

    public string Name { get; set; } = null!;

    public string? Translations { get; set; }

    public virtual ICollection<Person> Person { get; set; } = new List<Person>();
}
